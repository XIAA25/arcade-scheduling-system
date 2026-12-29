"""SearXNG's own Wikimedia Commons engine, left out of a strict search.

Wikimedia Commons has no safe search, and does have explicit pictures. So it only takes part when the admin allows those.
"""

from searx.engines import wikicommons
from searx.engines.wikicommons import about, page_size, paging, response

wikicommons.wc_search_type = "image"

categories = ["images"]
safesearch = True


def request(query, params):
    # SearXNG doesn't ask an engine without an address.
    params["url"] = None
    if params["safesearch"] < 2:
        wikicommons.request(query, params)
