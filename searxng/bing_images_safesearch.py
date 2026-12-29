"""SearXNG's own Bing Images engine, and the safe search level with it.

SearXNG says that its engine supports safe search, but never sends the level: Bing then always uses its middle one. Tried
on 2026-12-29: Bing takes the level from this cookie. When a newer SearXNG sends it itself, this file can go, with its
lines in settings.yml and docker-compose.yml.
"""

from searx.engines import bing_images
from searx.engines.bing_images import about, categories, paging, safesearch, time_range_support

LEVELS = {0: "OFF", 1: "DEMOTE", 2: "STRICT"}


def request(query, params):
    # SearXNG gives the known regions to the engine it loaded, which is this one.
    bing_images.traits = traits  # noqa: F821
    bing_images.request(query, params)
    params["cookies"]["SRCHHPGUSR"] = "ADLT=" + LEVELS[params["safesearch"]]


def response(resp):
    # A strict search without a result is an empty page, which SearXNG's engine takes for an error.
    return bing_images.response(resp) if resp.text.strip() else []
