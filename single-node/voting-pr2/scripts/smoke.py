"""Exercise the browser cookie contract and the Redis-to-PostgreSQL path."""

import argparse
import json
from http.cookiejar import CookieJar
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

direct = build_opener(ProxyHandler({}))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def open_page(browser, base):
    with browser.open(base + "/", timeout=4) as response:
        require(response.status == 200 and b"Weekend Poll" in response.read(), "Page failed to load")


def post_vote(browser, base, choice, expected_status=202):
    request = Request(
        base + "/api/vote", data=json.dumps({"choice": choice}).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with browser.open(request, timeout=4) as response:
            require(response.status == expected_status, f"Unexpected vote status: {response.status}")
            require(json.load(response) == {"status": "queued", "choice": choice}, "Unexpected vote body")
    except HTTPError as error:
        if error.code != expected_status:
            raise


def get_counts(base):
    with direct.open(base + "/api/results", timeout=4) as response:
        data = json.load(response)
    counts = data["counts"]
    require(data["total"] == sum(counts.values()), f"Inconsistent totals: {data}")
    return counts


def wait_for_counts(base, expected):
    deadline = monotonic() + 20
    while True:
        actual = get_counts(base)
        if actual == expected:
            return
        if monotonic() >= deadline:
            raise RuntimeError(f"Expected {expected}, got {actual}")
        sleep(0.25)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vote-url", default="http://127.0.0.1:5000")
    parser.add_argument("--result-url", default="http://127.0.0.1:5001")
    args = parser.parse_args()
    vote = args.vote_url.rstrip("/")
    result = args.result_url.rstrip("/")

    for base in (vote, result):
        open_page(direct, base)
        for endpoint in ("/healthz", "/readyz"):
            with direct.open(base + endpoint, timeout=4) as response:
                require(response.status == 200, f"Probe failed: {base}{endpoint}")

    first = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
    second = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
    open_page(first, vote)
    open_page(second, vote)
    baseline = get_counts(result)

    post_vote(first, vote, ["invalid"], 400)
    post_vote(first, vote, "mountains")
    wait_for_counts(result, baseline | {"mountains": baseline["mountains"] + 1})
    post_vote(first, vote, "coast")
    wait_for_counts(result, baseline | {"coast": baseline["coast"] + 1})
    post_vote(second, vote, "coast")
    wait_for_counts(result, baseline | {"coast": baseline["coast"] + 2})
    print("PASS: pages, probes, invalid payload, queued vote, replacement, independent voter")


if __name__ == "__main__":
    main()
