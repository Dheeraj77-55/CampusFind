"""CampusFind – Flask Web Application Entry Point.

Chanakya University · School of Engineering
Data Structures and Algorithms – V Semester, B.Tech, 2026–27
"""

import hmac
from datetime import date
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for

from config import Config
from database.db import CAMPUS_LOCATIONS, ITEM_CATEGORIES
from services.campusfind_service import CampusFindService


def _validate_item_form(form):
    """Validate Lost/Found item submission fields and return (data, errors)."""
    name = (form.get("name") or "").strip()
    category = (form.get("category") or "").strip()
    description = (form.get("description") or "").strip()
    location = (form.get("location") or "").strip()
    item_date = (form.get("date") or "").strip()

    errors = []
    if len(name) < 2:
        errors.append("Please enter an item name (at least 2 characters).")
    if not category:
        errors.append("Please select a category.")
    if len(description) < 5:
        errors.append("Please provide a short description (at least 5 characters).")
    if not location:
        errors.append("Please select or enter a campus location.")
    if not item_date:
        errors.append("Please provide the date.")

    data = {
        "name": name,
        "category": category,
        "description": description,
        "location": location,
        "date": item_date,
    }
    return data, errors


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    service = CampusFindService(
        db_path=app.config["DATABASE_PATH"],
        auto_seed=app.config.get("AUTO_SEED", True),
    )
    app.extensions["campusfind_service"] = service

    @app.context_processor
    def inject_globals():
        return {
            "app_name": app.config["APP_NAME"],
            "university_name": app.config["UNIVERSITY_NAME"],
            "school_name": app.config["SCHOOL_NAME"],
            "course_label": app.config["COURSE_LABEL"],
            "nav_counts": service.get_counts(),
            "categories": ITEM_CATEGORIES,
            "locations": CAMPUS_LOCATIONS,
            "today_iso": date.today().isoformat(),
        }

    # ------------------------------------------------------------------
    # 1. Dashboard
    # ------------------------------------------------------------------
    @app.route("/")
    def dashboard():
        counts = service.get_counts()
        activities = service.get_recent_activity(limit=8)
        all_active = service.get_all_items()
        recent_items = list(reversed(all_active[-6:]))
        return render_template(
            "dashboard.html",
            active_page="dashboard",
            counts=counts,
            activities=activities,
            recent_items=recent_items,
        )

    # ------------------------------------------------------------------
    # 2. Report Lost Item
    # ------------------------------------------------------------------
    @app.route("/report/lost", methods=["GET", "POST"])
    def report_lost():
        if request.method == "POST":
            data, errors = _validate_item_form(request.form)
            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template(
                    "report_item.html",
                    active_page="report_lost",
                    report_type="Lost",
                    form_data=data,
                )

            data["report_type"] = "Lost"
            data["status"] = "Open"
            created = service.create_item(data)
            _item, matches = service.get_match_suggestions_for_item(created["item_id"])
            if matches:
                flash(
                    f"Lost item {created['item_id']} ({created['name']}) recorded! "
                    f"Found {len(matches)} potential matching item(s) below.",
                    "success",
                )
                return redirect(url_for("match_suggestions", item_id=created["item_id"]))

            flash(
                f"Lost item {created['item_id']} ({created['name']}) recorded. "
                "No potential found matches are currently available.",
                "info",
            )
            return redirect(url_for("all_items"))

        return render_template(
            "report_item.html",
            active_page="report_lost",
            report_type="Lost",
            form_data={},
        )

    # ------------------------------------------------------------------
    # 3. Report Found Item
    # ------------------------------------------------------------------
    @app.route("/report/found", methods=["GET", "POST"])
    def report_found():
        if request.method == "POST":
            data, errors = _validate_item_form(request.form)
            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template(
                    "report_item.html",
                    active_page="report_found",
                    report_type="Found",
                    form_data=data,
                )

            data["report_type"] = "Found"
            data["status"] = "Open"
            created = service.create_item(data)
            flash(
                f"Found item {created['item_id']} ({created['name']}) recorded and "
                f"indexed under category '{created['category']}'.",
                "success",
            )
            return redirect(url_for("all_items"))

        return render_template(
            "report_item.html",
            active_page="report_found",
            report_type="Found",
            form_data={},
        )

    # ------------------------------------------------------------------
    # 4. All Items (F1 Linked List + F3 Bubble/Insertion Sort)
    # ------------------------------------------------------------------
    @app.route("/items")
    def all_items():
        category = (request.args.get("category") or "").strip()
        status = (request.args.get("status") or "").strip()
        report_type = (request.args.get("report_type") or "").strip()
        sort_by = request.args.get("sort_by", "name")
        if sort_by not in ("name", "date", "id"):
            sort_by = "name"
        algorithm = request.args.get("algorithm", "insertion")
        if algorithm not in ("bubble", "insertion"):
            algorithm = "insertion"
        order = request.args.get("order", "asc")
        reverse = order == "desc"

        result = service.list_items_filtered_and_sorted(
            category=category,
            status=status,
            report_type=report_type,
            sort_by=sort_by,
            algorithm=algorithm,
            reverse=reverse,
        )

        return render_template(
            "items.html",
            active_page="items",
            items=result["items"],
            chosen_algorithm=result["chosen_algorithm"],
            comparison=result["comparison"],
            total_active=result["total_active"],
            filtered_count=result["filtered_count"],
            filters={
                "category": category,
                "status": status,
                "report_type": report_type,
                "sort_by": sort_by,
                "algorithm": algorithm,
                "order": order,
            },
        )

    @app.route("/items/<item_id>/edit", methods=["GET", "POST"])
    def edit_item(item_id):
        item = service.get_item_by_id(item_id)
        if item is None:
            flash(f"Item {item_id} was not found among active records.", "danger")
            return redirect(url_for("all_items"))

        if request.method == "POST":
            data, errors = _validate_item_form(request.form)
            new_status = (request.form.get("status") or item["status"]).strip()
            new_type = (request.form.get("report_type") or item["report_type"]).strip()
            # Returned status is reserved exclusively for approved claim verification
            if item["status"] == "Returned":
                new_status = "Returned"
            elif new_status not in ("Open", "Claim Pending"):
                new_status = item["status"]
            if new_type not in ("Lost", "Found"):
                new_type = item["report_type"]

            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template(
                    "edit_item.html",
                    active_page="items",
                    item={**item, **data, "status": new_status, "report_type": new_type},
                )

            data["status"] = new_status
            data["report_type"] = new_type
            service.edit_item(item_id, data)
            flash(f"Item {item_id} has been updated.", "success")
            return redirect(url_for("all_items"))

        return render_template("edit_item.html", active_page="items", item=item)

    @app.route("/items/<item_id>/delete", methods=["POST"])
    def delete_item(item_id):
        deleted = service.delete_item(item_id)
        if deleted is None:
            flash(f"Item {item_id} could not be deleted (not found).", "warning")
        else:
            flash(
                f"Deleted {deleted['item_id']} ({deleted['name']}) and pushed it onto the Undo Stack. "
                "You can restore it anytime from 'Undo Deleted'.",
                "warning",
            )
        return redirect(url_for("all_items"))

    # ------------------------------------------------------------------
    # 5. Search Items (F2 Linear Search & Custom Hash Table)
    # ------------------------------------------------------------------
    @app.route("/search")
    def search_items():
        mode = request.args.get("mode", "linear_name")
        if mode not in ("linear_name", "linear_category", "hash_id", "hash_name"):
            mode = "linear_name"
        query = (request.args.get("q") or "").strip()

        search_result = None
        if query:
            search_result = service.search_records(mode=mode, query=query)

        return render_template(
            "search.html",
            active_page="search",
            mode=mode,
            query=query,
            search_result=search_result,
            id_hash_stats=service.id_table.collision_stats(),
        )

    # ------------------------------------------------------------------
    # 6. Match Suggestions (F4 Category Hash Table Matcher)
    # ------------------------------------------------------------------
    @app.route("/matches")
    def match_suggestions():
        focus_id = (request.args.get("item_id") or "").strip()
        show_all = request.args.get("show_all", "0") == "1"

        focused_group = None
        if focus_id:
            lost_item, matches = service.get_match_suggestions_for_item(focus_id)
            if lost_item is not None:
                focused_group = {
                    "lost_item": lost_item,
                    "matches": matches,
                    "match_count": len(matches),
                }
            else:
                flash(f"Item {focus_id} is not an active Lost item.", "warning")

        all_groups = service.get_all_match_suggestions()
        groups_with_matches = [g for g in all_groups if g["match_count"] > 0]
        no_match_groups = [g for g in all_groups if g["match_count"] == 0]

        return render_template(
            "matches.html",
            active_page="matches",
            focused_group=focused_group,
            groups_with_matches=groups_with_matches,
            no_match_groups=no_match_groups,
            show_all=show_all,
            total_lost_checked=len(all_groups),
        )

    # ------------------------------------------------------------------
    # 7. Manage Claims (F5 Linked FIFO Queue)
    # ------------------------------------------------------------------
    @app.route("/claims", methods=["GET", "POST"])
    def manage_claims():
        if request.method == "POST":
            item_id = (request.form.get("item_id") or "").strip()
            claimant_name = (request.form.get("claimant_name") or "").strip()
            claimant_id = (request.form.get("claimant_id") or "").strip()
            contact = (request.form.get("contact") or "").strip()
            proof_details = (request.form.get("proof_details") or "").strip()

            errors = []
            if not item_id:
                errors.append("Please select an item to claim.")
            if len(claimant_name) < 2:
                errors.append("Please enter the claimant's name.")
            if len(claimant_id) < 3:
                errors.append("Please enter a synthetic USN / Staff ID.")
            if "@" not in contact:
                errors.append("Please enter a valid campus email address.")
            if len(proof_details) < 5:
                errors.append("Please provide identifying details to verify ownership.")

            if errors:
                for err in errors:
                    flash(err, "danger")
            else:
                claim, err = service.submit_claim(
                    item_id=item_id,
                    claimant_name=claimant_name,
                    claimant_id=claimant_id,
                    contact=contact,
                    proof_details=proof_details,
                )
                if err:
                    flash(err, "danger")
                else:
                    flash(
                        f"Claim {claim['claim_id']} submitted and added to the REAR of the FIFO Queue.",
                        "success",
                    )
                    return redirect(url_for("manage_claims"))

        prefill_item_id = (request.args.get("item_id") or "").strip()
        is_reviewer = bool(session.get("is_reviewer", False))
        passcode_configured = bool(app.config.get("REVIEWER_PASSCODE"))
        pending_claims = service.get_pending_claims()
        all_claims = service.get_all_claims()
        claimable_items = service.get_claimable_items()

        def mask_name(full_name):
            parts = (full_name or "Student").split()
            if not parts:
                return "Applicant"
            if len(parts) == 1:
                return parts[0][:1] + "***"
            return f"{parts[0]} {parts[1][:1]}."

        def sanitize_claim(c):
            copy = dict(c)
            if not is_reviewer:
                copy["claimant_display"] = mask_name(copy.get("claimant_name", ""))
                copy["claimant_id"] = "Hidden"
                copy["contact"] = "Private"
                copy["proof_details"] = "Private – visible only to authorized reviewer."
            else:
                copy["claimant_display"] = copy.get("claimant_name", "")
            return copy

        pending_view = [sanitize_claim(c) for c in pending_claims]
        history_view = [sanitize_claim(c) for c in all_claims]

        return render_template(
            "claims.html",
            active_page="claims",
            pending_claims=pending_view,
            all_claims=history_view,
            claimable_items=claimable_items,
            prefill_item_id=prefill_item_id,
            is_reviewer=is_reviewer,
            passcode_configured=passcode_configured,
        )

    @app.route("/claims/reviewer-login", methods=["POST"])
    def reviewer_login():
        expected = app.config.get("REVIEWER_PASSCODE") or ""
        provided = (request.form.get("passcode") or "").strip()
        if not expected:
            flash(
                "Reviewer passcode is not configured on this server. Set the REVIEWER_PASSCODE environment variable.",
                "warning",
            )
            return redirect(url_for("manage_claims"))
        if hmac.compare_digest(provided, expected):
            session["is_reviewer"] = True
            flash("Reviewer verification mode unlocked.", "success")
        else:
            flash("Incorrect reviewer passcode.", "danger")
        return redirect(url_for("manage_claims"))

    @app.route("/claims/reviewer-logout", methods=["POST"])
    def reviewer_logout():
        session.pop("is_reviewer", None)
        flash("Signed out of reviewer verification mode.", "info")
        return redirect(url_for("manage_claims"))

    @app.route("/claims/process", methods=["POST"])
    def process_claim():
        if not session.get("is_reviewer", False):
            flash("Only an authorized reviewer can approve or reject claims.", "danger")
            return redirect(url_for("manage_claims"))
        decision = (request.form.get("decision") or "").strip()
        note = (request.form.get("reviewer_note") or "").strip()
        updated_claim, err = service.process_next_claim(decision=decision, reviewer_note=note)
        if err:
            flash(err, "warning")
        elif decision == "Approved":
            flash(
                f"Approved {updated_claim['claim_id']} (FIFO front). "
                f"Item {updated_claim['item_id']} is now marked Returned.",
                "success",
            )
        else:
            flash(
                f"Rejected {updated_claim['claim_id']} (FIFO front). "
                f"Item {updated_claim['item_id']} remains unreturned.",
                "info",
            )
        return redirect(url_for("manage_claims"))

    # ------------------------------------------------------------------
    # 8. Undo Deleted Items (F6 Linked LIFO Stack)
    # ------------------------------------------------------------------
    @app.route("/undo")
    def undo_deleted():
        stacked_items = service.get_undo_stack_items()
        top_item = service.peek_undo_top()
        return render_template(
            "undo.html",
            active_page="undo",
            stacked_items=stacked_items,
            top_item=top_item,
        )

    @app.route("/undo/restore", methods=["POST"])
    def undo_restore():
        restored = service.undo_last_delete()
        if restored is None:
            flash("The Undo Stack is empty — there are no deleted items to restore.", "warning")
        else:
            flash(
                f"Restored {restored['item_id']} ({restored['name']}) from the TOP of the Undo Stack. "
                "Linked List and Hash Table indexes have been updated.",
                "success",
            )
        return redirect(url_for("undo_deleted"))

    # ------------------------------------------------------------------
    # 9. Performance Analysis (F7 Live Benchmarks)
    # ------------------------------------------------------------------
    @app.route("/performance")
    def performance():
        benchmarks = service.get_performance_benchmarks()
        complexities = service.get_complexity_summary()
        return render_template(
            "performance.html",
            active_page="performance",
            benchmarks=benchmarks,
            complexities=complexities,
        )

    @app.route("/api/benchmarks")
    def api_benchmarks():
        return jsonify(service.get_performance_benchmarks())

    # ------------------------------------------------------------------
    # 10. About Project (Documentation & Viva Explanations)
    # ------------------------------------------------------------------
    @app.route("/about")
    def about():
        return render_template(
            "about.html",
            active_page="about",
            complexities=service.get_complexity_summary(),
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
