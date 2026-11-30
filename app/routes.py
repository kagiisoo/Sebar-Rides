from functools import wraps

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)
from flask_login import current_user, login_required, login_user, logout_user

from .models import RIDE_KINDS, Ride, User, db

bp = Blueprint("main", __name__)


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def home_for(user):
    return url_for(f"main.{user.role}_home")


@bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(home_for(current_user))
    return render_template("index.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "rider")
        if role not in ("rider", "driver"):  # admins are never self-registered
            role = "rider"
        if not name or not username or len(password) < 6:
            flash("Fill in all fields. Password needs at least 6 characters.")
        elif User.query.filter_by(username=username).first():
            flash("That username is taken.")
        else:
            user = User(
                name=name,
                username=username,
                role=role,
                phone=request.form.get("phone", "").strip()[:20],
                vehicle=request.form.get("vehicle", "").strip()[:120] if role == "driver" else "",
                plate=request.form.get("plate", "").strip().upper()[:20] if role == "driver" else "",
                approved=(role != "driver"),
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            if role == "driver":
                flash("Registered. An admin must approve you before you can accept rides.")
            return redirect(home_for(user))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip().lower()).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user)
            return redirect(home_for(user))
        flash("Wrong username or password.")
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.index"))


# ---------- Rider ----------

@bp.route("/rider")
@role_required("rider")
def rider_home():
    rides = Ride.query.filter_by(rider_id=current_user.id).order_by(Ride.created_at.desc()).all()
    available = User.query.filter_by(role="driver", approved=True, available=True).all()
    return render_template("rider.html", rides=rides, available=available)


@bp.route("/rider/new", methods=["GET", "POST"])
@role_required("rider")
def new_ride():
    if request.method == "POST":
        pickup = request.form.get("pickup", "").strip()[:120]
        destination = request.form.get("destination", "").strip()[:120]
        when = request.form.get("when", "").strip()[:60]
        kind = request.form.get("kind", "shopping")
        try:
            passengers = max(1, min(int(request.form.get("passengers", 1)), 15))
        except ValueError:
            passengers = 1
        if not pickup or not destination or not when or kind not in RIDE_KINDS:
            flash("Please fill in pickup, destination and time.")
        else:
            db.session.add(Ride(
                rider_id=current_user.id, pickup=pickup, destination=destination,
                when=when, passengers=passengers, kind=kind,
                note=request.form.get("note", "").strip()[:200],
            ))
            db.session.commit()
            flash("Request sent. Drivers can now see it.")
            return redirect(url_for("main.rider_home"))
    return render_template("new_ride.html")


@bp.route("/rider/cancel/<int:ride_id>", methods=["POST"])
@role_required("rider")
def cancel_ride(ride_id):
    ride = db.get_or_404(Ride, ride_id)
    if ride.rider_id != current_user.id:
        abort(403)
    if ride.status in ("open", "accepted"):
        ride.status = "cancelled"
        db.session.commit()
    return redirect(url_for("main.rider_home"))


# ---------- Driver ----------

@bp.route("/driver")
@role_required("driver")
def driver_home():
    open_rides = []
    if current_user.approved:
        # urgent requests first, then oldest first
        open_rides = (Ride.query.filter_by(status="open")
                      .order_by(Ride.kind.desc(), Ride.created_at).all())
    mine = (Ride.query.filter_by(driver_id=current_user.id)
            .order_by(Ride.created_at.desc()).all())
    return render_template("driver.html", open_rides=open_rides, mine=mine)


@bp.route("/driver/availability", methods=["POST"])
@role_required("driver")
def toggle_availability():
    if not current_user.approved:
        abort(403)
    current_user.available = not current_user.available
    db.session.commit()
    return redirect(url_for("main.driver_home"))


@bp.route("/driver/accept/<int:ride_id>", methods=["POST"])
@role_required("driver")
def accept_ride(ride_id):
    if not current_user.approved:
        abort(403)
    ride = db.get_or_404(Ride, ride_id)
    try:
        price = int(request.form.get("price", ""))
        if price < 0 or price > 5000:
            raise ValueError
    except ValueError:
        flash("Enter a price in rand (0 to 5000).")
        return redirect(url_for("main.driver_home"))
    if ride.status != "open":
        flash("Sorry, that ride was already taken or cancelled.")
    else:
        ride.driver_id, ride.price, ride.status = current_user.id, price, "accepted"
        db.session.commit()
        flash("Ride accepted. Call the rider to confirm.")
    return redirect(url_for("main.driver_home"))


@bp.route("/driver/complete/<int:ride_id>", methods=["POST"])
@role_required("driver")
def complete_ride(ride_id):
    ride = db.get_or_404(Ride, ride_id)
    if ride.driver_id != current_user.id:
        abort(403)
    if ride.status == "accepted":
        ride.status = "completed"
        db.session.commit()
    return redirect(url_for("main.driver_home"))


# ---------- Admin ----------

@bp.route("/admin")
@role_required("admin")
def admin_home():
    pending = User.query.filter_by(role="driver", approved=False).all()
    drivers = User.query.filter_by(role="driver", approved=True).all()
    rides = Ride.query.order_by(Ride.created_at.desc()).all()
    return render_template("admin.html", pending=pending, drivers=drivers, rides=rides)


@bp.route("/admin/approve/<int:user_id>", methods=["POST"])
@role_required("admin")
def approve_driver(user_id):
    user = db.get_or_404(User, user_id)
    if user.role == "driver":
        user.approved = request.form.get("approve") == "1"
        db.session.commit()
    return redirect(url_for("main.admin_home"))
