"""Fetch the numbers behind the profile cards from the GitHub API.

Private repos count toward every total, but their names are dropped here, so they
can never reach a card or the public Actions log. Archived repos and the profile repo
itself are skipped.
"""
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
KINDS = ["commits", "pull requests", "reviews", "issues", "new repos"]


def request(path, body=None):
    headers = {
        "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-cards",
    }
    data = json.dumps(body).encode() if body else None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, data, headers), timeout=60) as res:
                return json.load(res)
        except urllib.error.HTTPError as err:
            if err.code not in (403, 429, 500, 502, 503, 504) or attempt == 3:
                raise SystemExit(f"GitHub API returned HTTP {err.code}. Is STATS_TOKEN valid?") from None
            time.sleep(int(err.headers.get("Retry-After") or 30 * (attempt + 1)))


def graphql(query, **variables):
    res = request("/graphql", {"query": query, "variables": variables})
    if res.get("errors"):
        # Only the error type: messages can contain private repo names.
        raise SystemExit("GitHub GraphQL error: " + ", ".join({e.get("type", "unknown") for e in res["errors"]}))
    return res["data"]["user"]


def fetch_repos(user, archived):
    query = """query($user: String!, $archived: Boolean!, $after: String) { user(login: $user) {
      repositories(ownerAffiliations: OWNER, isFork: false, isArchived: $archived, first: 100, after: $after) {
        pageInfo { hasNextPage endCursor }
        nodes { nameWithOwner name isPrivate createdAt pushedAt primaryLanguage { name }
          languages(first: 20, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } } } } }"""
    repos, after = [], None
    while True:
        page = graphql(query, user=user, archived=archived, after=after)["repositories"]
        repos += page["nodes"]
        after = page["pageInfo"]["endCursor"]
        if not page["pageInfo"]["hasNextPage"]:
            return repos


def fetch_year(user, year):
    by_repo = "ByRepository(maxRepositories: 100) { repository { isPrivate } contributions { totalCount } }"
    query = """query($user: String!, $from: DateTime!, $to: DateTime!) { user(login: $user) {
      contributionsCollection(from: $from, to: $to) {
        totalCommitContributions totalPullRequestContributions totalPullRequestReviewContributions
        totalIssueContributions totalRepositoryContributions
        commitContributions%s pullRequestContributions%s pullRequestReviewContributions%s issueContributions%s
        repositoryContributions(first: 100) { nodes { repository { isPrivate } } }
        contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }""" % ((by_repo,) * 4)
    c = graphql(query, user=user, **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"})["contributionsCollection"]

    def private(key):
        return sum(r["contributions"]["totalCount"] for r in c[key] if r["repository"]["isPrivate"])

    public = {
        "commits": c["totalCommitContributions"] - private("commitContributionsByRepository"),
        "pull requests": c["totalPullRequestContributions"] - private("pullRequestContributionsByRepository"),
        "reviews": c["totalPullRequestReviewContributions"] - private("pullRequestReviewContributionsByRepository"),
        "issues": c["totalIssueContributions"] - private("issueContributionsByRepository"),
        "new repos": c["totalRepositoryContributions"]
        - sum(n["repository"]["isPrivate"] for n in c["repositoryContributions"]["nodes"]),
    }
    days = {d["date"]: d["contributionCount"] for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]}
    return {"total": c["contributionCalendar"]["totalContributions"], "public": public, "days": days}


def fetch_commit_hours(user, start, end, skip):
    """Count commits by [weekday][hour] in the local time each was made."""
    grid, seen = [[0] * 24 for _ in range(7)], set()
    spans = [(dt.date(y, 1, 1), min(dt.date(y, 12, 31), end)) for y in range(start.year, end.year + 1)]
    while spans:
        first, last = spans.pop()
        page = 1
        while True:
            q = urllib.parse.quote(f"author:{user} author-date:{first}..{last}")
            res = request(f"/search/commits?q={q}&per_page=100&page={page}")
            time.sleep(2.2)  # The search API allows 30 requests a minute.
            if res["total_count"] > 1000 and first < last:  # Search returns at most 1,000 results.
                mid = first + (last - first) // 2
                spans += [(first, mid), (mid + dt.timedelta(1), last)]
                break
            for item in res["items"]:
                if item["sha"] not in seen and item["repository"]["full_name"] not in skip:
                    seen.add(item["sha"])
                    when = item["commit"]["author"]["date"]
                    grid[dt.date.fromisoformat(when[:10]).weekday()][int(when[11:13])] += 1
            if page * 100 >= min(res["total_count"], 1000):
                break
            page += 1
    return grid


def fetch(user):
    today = dt.datetime.now(dt.timezone.utc).date()
    created = dt.date.fromisoformat(graphql("query($user: String!) { user(login: $user) { createdAt } }", user=user)["createdAt"][:10])
    years = {str(y): fetch_year(user, y) for y in range(created.year, today.year + 1)}
    archived = {r["nameWithOwner"] for r in fetch_repos(user, True)}
    repos = [
        {
            "name": None if r["isPrivate"] else r["name"],
            "created": r["createdAt"][:4],
            "pushed": (r["pushedAt"] or r["createdAt"])[:4],
            "language": (r["primaryLanguage"] or {}).get("name"),
            "sizes": {e["node"]["name"]: e["size"] for e in r["languages"]["edges"]},
        }
        for r in fetch_repos(user, False)
        if r["name"].lower() != user.lower()  # The profile repo only holds this script.
    ]
    return {"today": str(today), "years": years, "repos": repos, "hours": fetch_commit_hours(user, created, today, archived)}
