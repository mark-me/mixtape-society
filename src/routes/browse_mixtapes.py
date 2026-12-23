import json
from datetime import date
from pathlib import Path
from tempfile import SpooledTemporaryFile

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    get_flashed_messages,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)

from werkzeug.exceptions import RequestEntityTooLarge

from auth import check_auth, require_auth
from common.logging import Logger, NullLogger
from mixtape_manager import MixtapeManager
from mixtape_manager.portability import BackupError, restore_backup, write_backup
from mixtape_manager.sharing import TERMS, share_state
from mixtape_manager.small_covers import SIZES as COVER_SIZES
from preferences import PreferencesManager
from security import allow_upload, upload_too_large
from utils import get_version

# A backup larger than this is refused before it is read
MAX_BACKUP_UPLOAD = 1024 * 1024 * 1024


def create_browser_blueprint(
    mixtape_manager: MixtapeManager,
    func_processing_status: any,
    logger: Logger | None = None,
) -> Blueprint:
    """
    Creates and configures the Flask blueprint for browsing, playing, and managing mixtapes.

    Sets up routes for listing mixtapes, serving cover images and files, deleting mixtapes, and handling authentication for all routes in the blueprint.

    Args:
        mixtape_manager (MixtapeManager): The manager instance for retrieving and managing mixtapes.
        func_processing_status (any): A function to check the current indexing or processing status.
        logger (Logger): The logger instance for error reporting.

    Returns:
        Blueprint: The configured Flask blueprint for browsing and managing mixtapes.
    """
    browser = Blueprint("browse_mixtapes", __name__, template_folder="../templates")

    logger: Logger = logger or NullLogger()

    def _deep_search_mixtapes(mixtapes: list[dict], query: str) -> list[dict]:
        """
        Performs a deep search across mixtape tracks, artists, albums, and liner notes.
        
        Args:
            mixtapes: List of mixtape dictionaries to search
            query: Search query string (case-insensitive)
            
        Returns:
            Filtered list of mixtapes matching the search query
        """
        if not query:
            return mixtapes
            
        query_lower = query.lower()
        results = []
        
        for mixtape in mixtapes:
            # Search in mixtape title
            if query_lower in mixtape.get('title', '').lower():
                results.append(mixtape)
                continue
            
            # Search in liner notes
            if query_lower in mixtape.get('liner_notes', '').lower():
                results.append(mixtape)
                continue
                
            # Search within tracks
            tracks = mixtape.get('tracks', [])
            found = False
            for track in tracks:
                # Search track name
                if query_lower in track.get('track', '').lower():
                    found = True
                    break
                # Search artist
                if query_lower in track.get('artist', '').lower():
                    found = True
                    break
                # Search album
                if query_lower in track.get('album', '').lower():
                    found = True
                    break
                    
            if found:
                results.append(mixtape)
                
        return results

    @browser.route("/")
    @require_auth
    def browse() -> Response:
        """
        Renders the browse mixtapes page or indexing progress if active.

        Checks for ongoing indexing and shows progress if active. Otherwise, lists all mixtapes.
        Supports sorting by title, date (created/updated), and track count with ascending/descending order.
        Supports search by title (client-side) and deep search by tracks/artists/albums (server-side).

        Returns:
            Response: The rendered template for mixtapes or indexing progress.
        """
        from flask import request
        
        # Get sorting parameters from query string
        sort_by = request.args.get('sort_by', 'updated_at')  # default: most recent
        sort_order = request.args.get('sort_order', 'desc')  # default: descending
        search_query = request.args.get('search', '').strip()
        search_deep = request.args.get('deep', '').lower() == 'true'
        
        mixtapes = mixtape_manager.list_all()
        
        # Apply deep search if requested (searches within tracks, artists, albums)
        if search_query and search_deep:
            mixtapes = _deep_search_mixtapes(mixtapes, search_query)
        
        # Apply sorting
        if sort_by == 'title':
            mixtapes.sort(key=lambda x: x.get('title', '').lower(), 
                         reverse=(sort_order == 'desc'))
        elif sort_by == 'created_at':
            mixtapes.sort(key=lambda x: x.get('created_at') or '', 
                         reverse=(sort_order == 'desc'))
        elif sort_by == 'updated_at':
            mixtapes.sort(key=lambda x: x.get('updated_at') or x.get('created_at') or '', 
                         reverse=(sort_order == 'desc'))
        elif sort_by == 'track_count':
            mixtapes.sort(key=lambda x: len(x.get('tracks', [])), 
                         reverse=(sort_order == 'desc'))
        
        for mixtape in mixtapes:
            mixtape["share"] = share_state(mixtape)

        restored = get_flashed_messages(category_filter=["restore"])
        return render_template("browse_mixtapes.html", 
                             mixtapes=mixtapes,
                             cover_sizes=COVER_SIZES,
                             sort_by=sort_by,
                             sort_order=sort_order,
                             search_query=search_query,
                             search_deep=search_deep,
                             restore_result=json.loads(restored[-1]) if restored else None)

    @browser.route("/backup")
    @require_auth
    def download_backup() -> Response:
        """
        Sends a backup of all mixtapes, their covers and the gift preferences as a .zip.

        Returns:
            Response: The .zip, as a download.
        """
        archive = SpooledTemporaryFile(max_size=32 * 1024 * 1024)
        count = write_backup(
            mixtape_manager,
            Path(current_app.config["DATA_ROOT"]) / "preferences.json",
            archive,
            get_version(),
        )
        archive.seek(0)
        logger.info(f"Backup of {count} mixtapes downloaded")
        return send_file(
            archive,
            mimetype="application/zip",
            as_attachment=True,
            download_name=f"mixtape-society-backup-{date.today().isoformat()}.zip",
        )

    @browser.route("/backup/restore", methods=["POST"])
    @allow_upload(MAX_BACKUP_UPLOAD)
    @require_auth
    def restore() -> Response:
        """
        Adds the mixtapes of an uploaded backup that are not here yet.

        The outcome is shown on the browse page: what was restored, what was left out, and
        which tracks this server's library does not have.

        Returns:
            Response: A redirect to the browse page.
        """
        # A backup larger than allow_upload lets in never gets here: see restore_too_large
        upload = request.files.get("backup")
        if not upload or not upload.filename:
            outcome = {"error": "Choose a backup file to restore"}
        else:
            preferences = PreferencesManager(data_root=current_app.config["DATA_ROOT"], logger=logger)
            try:
                result = restore_backup(
                    mixtape_manager,
                    preferences.preferences_path,
                    PreferencesManager.DEFAULT_PREFERENCES,
                    upload.stream,
                    _track_lookup(),
                )
            except BackupError as e:
                outcome = {"error": str(e)}
            else:
                outcome = {
                    "restored": result.restored,
                    "skipped": result.skipped,
                    "invalid": result.invalid,
                    "missing_tracks": result.missing_tracks,
                    "tracks_checked": result.tracks_checked,
                    "preferences_restored": result.preferences_restored,
                }
                logger.info(
                    f"Backup restored: {len(result.restored)} added, {len(result.skipped)} skipped, "
                    f"{len(result.invalid)} invalid, {len(result.missing_tracks)} with missing tracks"
                )
        flash(json.dumps(outcome), "restore")
        return redirect(url_for("browse_mixtapes.browse"))

    @browser.errorhandler(RequestEntityTooLarge)
    def restore_too_large(error: RequestEntityTooLarge):
        """
        Shows a backup that is too large on the browse page, as the other restore outcomes are.
        """
        if request.endpoint != "browse_mixtapes.restore":
            return upload_too_large(error)
        flash(json.dumps({"error": "This backup is larger than the app accepts"}), "restore")
        return redirect(url_for("browse_mixtapes.browse"))

    def _track_lookup():
        """
        Tells whether a track path is in the library, or None while the library cannot be asked.
        """
        if func_processing_status(current_app.config["DATA_ROOT"]):
            return None
        collection = mixtape_manager.collection

        def exists(path: str) -> bool:
            try:
                return collection.get_track(path=Path(path)) is not None
            except Exception:
                # Not known, rather than missing
                return True

        try:
            collection.get_track(path=Path("."))
        except Exception:
            logger.warning("The library could not be asked whether the restored tracks are in it")
            return None
        return exists

    @browser.route("/covers/<int:size>/<name>.jpg")
    @require_auth
    def small_cover(size: int, name: str) -> Response:
        """
        Serves a mixtape's cover at a smaller size, for the tiles on this page.

        The browser asks each time whether it changed (no max-age), so another cover shows at once.

        Args:
            size: One of the sizes in mixtape_manager.small_covers.
            name: The cover's file name without its extension.

        Returns:
            Response: The smaller cover, or the cover itself if that can't be made; 404 for
            another size or a cover that isn't there.
        """
        cover = mixtape_manager.small_cover(name, size) if size in COVER_SIZES else None
        if cover is None:
            abort(404)
        return send_from_directory(cover.parent, cover.name)

    @browser.route("/files/<path:filename>")
    @require_auth
    def files(filename: str) -> Response:
        """
        Serves a mixtape file from the mixtape directory.

        Returns the requested file as a Flask response for download or display.

        Args:
            filename: The path to the mixtape file within the mixtape directory.

        Returns:
            Response: A Flask response serving the requested file.
        """
        return send_from_directory(current_app.config["MIXTAPE_DIR"], filename)

    @browser.route("/sharing/<slug>", methods=["GET", "POST"])
    @require_auth
    def sharing(slug: str) -> Response:
        """
        Tells whether a mixtape is shared, or shares it for a time or withdraws it.

        A POST takes JSON: {"term": "forever" | "day" | "week" | "month"} to share the mixtape
        for that long from now, or {"term": null} to withdraw it.

        Args:
            slug: The mixtape's slug.

        Returns:
            Response: JSON with "shared", "until" and, when it is not shared, "reason"; 404 if
            there is no such mixtape, 400 for a request it can't follow.
        """
        if request.method == "GET":
            state = mixtape_manager.share_state_of(slug)
            if state is None:
                return jsonify({"error": "Mixtape not found"}), 404
            return jsonify(state)

        body = request.get_json(silent=True) if request.is_json else None
        if not isinstance(body, dict) or "term" not in body:
            return jsonify({"error": "Send JSON with a term"}), 400
        term = body["term"]
        if term is not None and term not in TERMS:
            return jsonify({"error": f"The term is one of {', '.join(TERMS)}, or null"}), 400
        try:
            state = mixtape_manager.set_sharing(slug, term)
        except FileNotFoundError:
            return jsonify({"error": "Mixtape not found"}), 404
        logger.info(f"Sharing of '{slug}': {'withdrawn' if term is None else term}")
        return jsonify(state)

    @browser.route("/copy/<slug>", methods=["POST"])
    @require_auth
    def copy_mixtape(slug: str) -> Response:
        """
        Copies a mixtape to a new one, which isn't shared yet.

        Takes JSON with the "title" of the copy, from which its link is made.

        Args:
            slug: The slug of the mixtape to copy.

        Returns:
            Response: JSON with the "slug" of the copy and the "url" of the editor with it; 404
            if there is no such mixtape, 400 without a title or with one over 200 characters.
        """
        body = request.get_json(silent=True) if request.is_json else None
        title = body.get("title") if isinstance(body, dict) else None
        if not isinstance(title, str) or not 0 < len(title := title.strip()) <= 200:
            return jsonify({"error": "Send a title of 1 to 200 characters"}), 400
        try:
            new_slug = mixtape_manager.copy(slug, title)
        except FileNotFoundError:
            return jsonify({"error": "Mixtape not found"}), 404
        except Exception:
            logger.exception("Error copying mixtape")
            return jsonify({"error": "Could not copy the mixtape"}), 500
        return jsonify({"slug": new_slug, "url": url_for("editor.edit_mixtape", slug=new_slug)})

    @browser.route("/delete/<slug>", methods=["POST"])
    @require_auth
    def delete_mixtape(slug: str) -> Response:
        """
        Deletes a mixtape and its associated cover image.

        Removes the mixtape JSON file and cover image from disk if they exist. Returns a 200 response on success or 404 if the mixtape is not found.

        Args:
            slug: The unique identifier for the mixtape to delete.

        Returns:
            Response: An empty response with status 200 if successful, or 404 if the mixtape does not exist.
        """
        try:
            # First check if it exists
            json_path = mixtape_manager.path_mixtapes / f"{slug}.json"
            if not json_path.exists():
                return jsonify({"success": False, "error": "Mixtape not found"}), 404

            mixtape_manager.delete(slug)
            return jsonify({"success": True}), 200

        except Exception:
            logger.exception("Error deleting mixtape")
            return jsonify({"success": False, "error": "Could not delete the mixtape"}), 500

    @browser.before_request
    def blueprint_require_auth() -> Response | None:
        """
        Ensures authentication for all routes in the browse_mixtapes blueprint.

        Checks if the user is authenticated before allowing access to any route in this blueprint. Redirects unauthenticated users to the landing page.

        Returns:
            Response or None: A redirect response to the landing page if not authenticated, otherwise None.
        """
        # Protect everything in this blueprint
        if not check_auth():
            return redirect(url_for("landing"))

    return browser
