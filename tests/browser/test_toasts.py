"""The toasts the pages show one at a time, from a queue."""

from playwright.sync_api import Page, expect

TOASTS = "/static/js/common/toastSystem.js"


def _toasts(player: Page):
    return player.locator("#toast-container .toast")


def test_a_toast_asked_for_while_another_fades_out_goes_away_in_its_time(player: Page):
    player.evaluate(
        f"""async () => {{
            const toasts = await import('{TOASTS}');
            const first = toasts.showInfoToast('First', {{ duration: 10000 }});
            first.dismiss();
            toasts.showInfoToast('Second', {{ duration: 500 }});
        }}"""
    )

    expect(_toasts(player)).to_have_text(["Info Second"], use_inner_text=True)
    expect(_toasts(player)).to_have_count(0, timeout=3000)


def test_a_toast_that_makes_way_for_a_pwa_toast_comes_back_after_it(player: Page):
    player.evaluate(
        f"""async () => {{
            const toasts = await import('{TOASTS}');
            toasts.showInfoToast('Waiting for the track', {{ duration: 10000 }});
            window.pwaToast = toasts.showPWAToast('Back online', {{ duration: 10000 }});
        }}"""
    )
    expect(_toasts(player)).to_have_count(1)
    expect(_toasts(player)).to_contain_text("Back online")

    player.evaluate("() => window.pwaToast.dismiss()")

    expect(_toasts(player)).to_have_count(1)
    expect(_toasts(player)).to_contain_text("Waiting for the track")
