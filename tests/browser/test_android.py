"""On Android the player gives the lock screen and car display the track and its cover."""

from conftest import SLUG, open_player, wait_until_playing

ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)

ARTWORK = """() => [...(navigator.mediaSession.metadata?.artwork || [])]
    .map((image) => ({ file: image.src.split('/').pop(), sizes: image.sizes }))"""


def test_the_lock_screen_gets_each_cover_size_at_its_own_size(browser, app_url: str):
    context = browser.new_context(user_agent=ANDROID)
    try:
        page = context.new_page()
        player = open_player(page, f"{app_url}/play/share/{SLUG}")
        player.click("#big-play-btn")
        wait_until_playing(player, "First")

        artwork = player.evaluate(ARTWORK)

        assert artwork, "No artwork in the Media Session"
        for image in artwork:
            assert image["file"].endswith(f"_{image['sizes']}.jpg"), image
    finally:
        context.close()
