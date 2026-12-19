"""An address no mixtape or file can have is not found, rather than a server error (#409)."""

import pytest

# Longer than a file name may be, and with a null byte, which no file name has
ODD_SLUGS = ["x" * 300, "%00", "a%00b"]
ADDRESSES = [
    "/play/share/{slug}",
    "/play/gift-playful/{slug}",
    "/play/gift-elegant/{slug}",
    "/play/embed/{slug}",
    "/play/share/{slug}/playlist.m3u8",
    "/play/share/{slug}/offline.json",
    "/play/share/{slug}/manifest.json",
    "/play/share/{slug}/icon-180.png",
    "/qr/{slug}.png",
    "/qr/{slug}/download",
    "/og/cover/{slug}.jpg",
    "/play/{slug}.mp3",
]


@pytest.mark.parametrize("address", ADDRESSES)
@pytest.mark.parametrize("slug", ODD_SLUGS)
def test_an_address_no_file_can_have_is_not_found(client, address, slug):
    response = client.get(address.format(slug=slug))

    assert response.status_code == 404


@pytest.mark.parametrize("slug", ODD_SLUGS)
def test_the_owner_gets_not_found_too(owner, slug):
    assert owner.get(f"/editor/{slug}").status_code == 404
