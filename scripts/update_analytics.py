
"""Generate lifetime GitHub contribution analytics.
No third-party packages required.
"""

import datetime as dt
import json
import os
import pathlib
import urllib.request
import urllib.parse
import html
import collections

ROOT = pathlib.Path(__file__).resolve().parents[1]

USER = "lokesh95159"

COLORS = [
    "#22d3ee",
    "#a78bfa",
    "#f472b6",
    "#fbbf24",
    "#34d399",
    "#60a5fa",
    "#fb7185",
    "#c4b5fd"
]

UTC = dt.timezone.utc


# =====================================================
# GITHUB API REQUEST
# =====================================================

def request(url, body=None):

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "research-profile-analytics",
        "Authorization": "Bearer " + os.environ["GH_TOKEN"],
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json"
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body else None,
        headers=headers
    )

    with urllib.request.urlopen(req, timeout=60) as response:
        return json.load(response)


# =====================================================
# GRAPHQL CONTRIBUTION QUERY
# =====================================================

QUERY = """
query(
    $login: String!,
    $from: DateTime!,
    $to: DateTime!
) {
    user(login: $login) {

        followers {
            totalCount
        }

        contributionsCollection(
            from: $from,
            to: $to
        ) {

            totalCommitContributions

            totalIssueContributions

            totalPullRequestContributions

            totalPullRequestReviewContributions

            totalRepositoryContributions

            restrictedContributionsCount

            contributionCalendar {

                totalContributions

                weeks {

                    contributionDays {

                        date

                        contributionCount

                    }
                }
            }
        }
    }
}
"""


def fetch_contributions(start, end):

    response = request(
        "https://api.github.com/graphql",
        {
            "query": QUERY,
            "variables": {
                "login": USER,
                "from": start.isoformat(),
                "to": end.isoformat()
            }
        }
    )

    if response.get("errors"):

        raise RuntimeError(
            "GitHub GraphQL returned errors: "
            + str(response["errors"])
        )

    user = response["data"]["user"]

    if user is None:
        raise RuntimeError("GitHub user not found.")

    return user


# =====================================================
# COLLECT LIFETIME CONTRIBUTIONS
# =====================================================

def collect():

    today = dt.datetime.now(UTC)

    # Get GitHub account creation date.

    profile = request(
        f"https://api.github.com/users/{USER}"
    )

    created_at = dt.datetime.fromisoformat(
        profile["created_at"].replace("Z", "+00:00")
    )

    joined = created_at.date()

    print("GitHub account created:", joined)

    # Lifetime contribution storage.

    lifetime_days = {}

    totals = {
        "commits": 0,
        "pull_requests": 0,
        "issues": 0,
        "reviews": 0,
        "repositories_created": 0
    }

    field_mapping = {
        "commits": "totalCommitContributions",
        "pull_requests": "totalPullRequestContributions",
        "issues": "totalIssueContributions",
        "reviews": "totalPullRequestReviewContributions",
        "repositories_created": "totalRepositoryContributions"
    }

    first_day = joined

    # GitHub limits each contribution query to one year.
    # Retrieve separate, non-overlapping 365-day periods.

    while first_day <= today.date():

        last_day = min(
            first_day + dt.timedelta(days=364),
            today.date()
        )

        start = dt.datetime.combine(
            first_day,
            dt.time.min,
            tzinfo=UTC
        )

        start = max(start, created_at)

        end = min(
            today,
            dt.datetime.combine(
                last_day,
                dt.time.max,
                tzinfo=UTC
            )
        )

        print(
            "Collecting contributions:",
            first_day,
            "to",
            last_day
        )

        user = fetch_contributions(start, end)

        collection = user["contributionsCollection"]

        calendar = collection["contributionCalendar"]

        # Aggregate lifetime contribution categories.

        for key, field in field_mapping.items():

            totals[key] += collection.get(field, 0)

        # Store daily contribution counts without duplicates.

        for week in calendar["weeks"]:

            for day in week["contributionDays"]:

                date = day["date"]

                if (
                    first_day.isoformat()
                    <= date
                    <= last_day.isoformat()
                ):

                    lifetime_days[date] = day["contributionCount"]

        first_day = last_day + dt.timedelta(days=1)

    # Build a complete chronological lifetime calendar.

    lifetime_dates = [
        (joined + dt.timedelta(days=i)).isoformat()
        for i in range(
            (today.date() - joined).days + 1
        )
    ]

    lifetime_counts = [
        lifetime_days.get(date, 0)
        for date in lifetime_dates
    ]

    lifetime_total = sum(lifetime_counts)

    # =================================================
    # LIFETIME STREAK CALCULATION
    # =================================================

    current = 0
    longest = 0

    for count in lifetime_counts:

        if count > 0:
            current += 1
        else:
            current = 0

        longest = max(longest, current)

    current_streak = 0

    streak_counts = (
        lifetime_counts
        if lifetime_counts and lifetime_counts[-1] > 0
        else lifetime_counts[:-1]
    )

    for count in reversed(streak_counts):

        if count == 0:
            break

        current_streak += 1

    active_days = sum(
        count > 0
        for count in lifetime_counts
    )

    # =================================================
    # CONTRIBUTIONS BY YEAR
    # =================================================

    yearly_contributions = collections.defaultdict(int)

    for date, count in zip(
        lifetime_dates,
        lifetime_counts
    ):

        year = date[:4]

        yearly_contributions[year] += count

    # =================================================
    # LAST 365 DAYS CONTRIBUTION HEATMAP
    # =================================================

    annual_start = today.date() - dt.timedelta(days=364)

    dates = [
        (annual_start + dt.timedelta(days=i)).isoformat()
        for i in range(365)
    ]

    counts = [
        lifetime_days.get(date, 0)
        for date in dates
    ]

    annual_contributions = sum(counts)

    # =================================================
    # PUBLIC REPOSITORY ANALYTICS
    # =================================================

    repos = []

    for page in range(1, 101):

        batch = request(
            f"https://api.github.com/users/{USER}/repos"
            f"?type=owner&per_page=100&page={page}"
        )

        repos.extend(
            repo for repo in batch
            if not repo.get("private", False)
        )

        if len(batch) < 100:
            break

    # =================================================
    # PROGRAMMING LANGUAGE ANALYTICS
    # =================================================

    languages = collections.Counter()

    for repo in repos:

        if not repo["fork"]:

            language_data = request(
                repo["languages_url"]
            )

            languages.update(language_data)

    # =================================================
    # PUBLIC DISCUSSION THREADS
    # =================================================

    threads = None

    try:

        threads = sum(

            request(

                "https://api.github.com/search/issues?"

                + urllib.parse.urlencode({

                    "q": (
                        f"commenter:{USER} "
                        f"is:{kind} is:public"
                    ),

                    "per_page": 1

                })

            )["total_count"]

            for kind in ["issue", "pr"]

        )

    except Exception as error:

        print(
            "Discussion search unavailable:",
            error
        )

    # =================================================
    # FINAL ANALYTICS DATA
    # =================================================

    result = {

        "updated": today.isoformat(timespec="seconds"),

        "account_created": joined.isoformat(),

        "lifetime_from": joined.isoformat(),

        "lifetime_to": today.date().isoformat(),

        "from": dates[0],

        "to": dates[-1],

        "dates": dates,

        "counts": counts,

        "contributions": lifetime_total,

        "all_time_contributions": lifetime_total,

        "annual_contributions": annual_contributions,

        "commits": totals["commits"],

        "pull_requests": totals["pull_requests"],

        "issues": totals["issues"],

        "reviews": totals["reviews"],

        "repositories_created": totals["repositories_created"],

        "current_streak": current_streak,

        "longest_streak": longest,

        "active_days": active_days,

        "followers": profile["followers"],

        "repositories": len(repos),

        "stars": sum(
            repo["stargazers_count"]
            for repo in repos
        ),

        "forks": sum(
            repo["forks_count"]
            for repo in repos
        ),

        "discussion_threads": threads,

        "languages": dict(
            languages.most_common(8)
        ),

        "yearly_contributions": dict(
            yearly_contributions
        )

    }

    print("Lifetime contributions:", lifetime_total)

    print("Lifetime commit contributions:", totals["commits"])

    print("Annual contributions:", annual_contributions)

    print("Longest lifetime streak:", longest)

    print("Lifetime active days:", active_days)

    return result


# =====================================================
# GENERATE PROFESSIONAL SVG DASHBOARD
# =====================================================

def svg(d):

    w, h = 900, 584

    e = html.escape

    s = [

        f'''
        <svg xmlns="http://www.w3.org/2000/svg"
             viewBox="0 0 {w} {h}"
             role="img"
             aria-labelledby="title desc">

        <title id="title">
            GitHub Lifetime Contribution Intelligence
        </title>

        <desc id="desc">
            {e("Lifetime GitHub API snapshot" if d else "Awaiting first successful workflow run")}
        </desc>

        <defs>

            <linearGradient id="g">

                <stop stop-color="#22d3ee"/>

                <stop offset=".5"
                      stop-color="#a78bfa"/>

                <stop offset="1"
                      stop-color="#f472b6"/>

            </linearGradient>

        </defs>

        <rect x="1" y="1"
              width="898"
              height="582"
              rx="22"
              fill="#0b1222"
              stroke="#334155"/>

        <rect x="20" y="18"
              width="860"
              height="4"
              rx="2"
              fill="url(#g)"/>

        '''

    ]

    def text(
        x,
        y,
        value,
        size=16,
        color="#dbeafe",
        weight=400
    ):

        s.append(

            f'''
            <text x="{x}"
                  y="{y}"
                  font-family="system-ui,Segoe UI,sans-serif"
                  font-size="{size}"
                  font-weight="{weight}"
                  fill="{color}">{e(str(value))}</text>
            '''

        )

    # Dashboard heading.

    text(
        25,
        53,
        "GITHUB / LIFETIME CONTRIBUTION INTELLIGENCE",
        23,
        "#e2e8f0",
        700
    )

    subtitle = (

        f"{d['account_created']} — {d['lifetime_to']} UTC"
        " | Lifetime GitHub activity"

        if d

        else "Awaiting first successful workflow run"

    )

    text(
        25,
        75,
        subtitle,
        13,
        "#a7b5d0"
    )

    # =================================================
    # LIFETIME METRIC CARDS
    # =================================================

    keys = [

        (
            "Lifetime contributions",
            "all_time_contributions"
        ),

        (
            "Lifetime commit contributions",
            "commits"
        ),

        (
            "Current streak (days)",
            "current_streak"
        ),

        (
            "Longest streak (days)",
            "longest_streak"
        ),

        (
            "Lifetime pull requests",
            "pull_requests"
        ),

        (
            "Lifetime issues opened",
            "issues"
        ),

        (
            "Lifetime PR reviews",
            "reviews"
        ),

        (
            "Lifetime active days",
            "active_days"
        ),

        (
            "Public repositories",
            "repositories"
        ),

        (
            "Repository stars",
            "stars"
        ),

        (
            "Repository forks",
            "forks"
        ),

        (
            "Discussion threads*",
            "discussion_threads"
        )

    ]

    for i, (label, key) in enumerate(keys):

        x = 25 + i % 4 * 216

        y = 92 + i // 4 * 71

        color = COLORS[i % len(COLORS)]

        s.append(

            f'''
            <rect x="{x}"
                  y="{y}"
                  width="202"
                  height="62"
                  rx="10"
                  fill="#142037"
                  stroke="#273650"/>

            <rect x="{x}"
                  y="{y + 10}"
                  width="3"
                  height="42"
                  rx="1.5"
                  fill="{color}"/>
            '''

        )

        text(
            x + 12,
            y + 20,
            label,
            12,
            "#afbdd3"
        )

        value = d.get(key) if d else None

        text(
            x + 12,
            y + 49,
            f"{value:,}" if value is not None else "—",
            25,
            color,
            700
        )

    # =================================================
    # CONTRIBUTION CALENDAR — LAST 365 DAYS
    # =================================================

    calendar_title = (
        "CONTRIBUTION CALENDAR · LAST 365 DAYS"
    )

    if d:

        calendar_title += (
            f" · {d['annual_contributions']:,} contributions"
        )

    text(
        25,
        332,
        calendar_title,
        15,
        "#e2e8f0",
        700
    )

    if d:

        first = dt.date.fromisoformat(
            d["dates"][0]
        )

        offset = (
            first.weekday() + 1
        ) % 7

        maximum = max(
            d["counts"] + [1]
        )

        palette = [

            "#1e293b",

            "#2d4274",

            "#6750aa",

            "#a855f7",

            "#22d3ee"

        ]

        for i, count in enumerate(d["counts"]):

            position = i + offset

            x = 26 + (position // 7) * 16

            y = 349 + (position % 7) * 15

            level = (

                0

                if count == 0

                else min(

                    4,

                    1 + int(

                        3 * (count - 1)

                        / max(1, maximum - 1)

                    )

                )

            )

            date = d["dates"][i]

            s.append(

                f'''
                <rect x="{x}"
                      y="{y}"
                      width="12"
                      height="12"
                      rx="2"
                      fill="{palette[level]}">

                    <title>
                        {date}: {count} contributions
                    </title>

                </rect>
                '''

            )

    else:

        text(
            25,
            382,
            "Contribution heatmap will be populated from GitHub.",
            18,
            "#94a3b8"
        )

    # =================================================
    # TOP PROGRAMMING LANGUAGES
    # =================================================

    text(
        25,
        474,
        "TOP LANGUAGES · PUBLIC OWNED NON-FORK REPOSITORIES",
        13,
        "#e2e8f0",
        700
    )

    languages = (
        d.get("languages", {})
        if d
        else {}
    )

    total = sum(languages.values())

    x = 25

    if total:

        for i, (language, count) in enumerate(
            languages.items()
        ):

            color = COLORS[i % len(COLORS)]

            width = count / total * 850

            s.append(

                f'''
                <rect x="{x:.2f}"
                      y="486"
                      width="{width:.2f}"
                      height="9"
                      fill="{color}"/>
                '''

            )

            x += width

            text(
                25 + i % 4 * 216,
                514 + i // 4 * 18,
                f"{language} {count / total:.1%}",
                12,
                color
            )

    else:

        text(
            25,
            506,
            "No language snapshot available yet.",
            13,
            "#94a3b8"
        )

    # =================================================
    # DASHBOARD FOOTNOTES
    # =================================================

    text(
        25,
        559,
        "* Public issue/PR threads matched by commenter search, not individual comments.",
        11,
        "#a7b5d0"
    )

    text(
        25,
        575,
        "Lifetime API-visible activity; repositories and languages are current; heatmap covers 365 days.",
        10,
        "#a7b5d0"
    )

    s.append("</svg>")

    return "".join(s)


# =====================================================
# SAVE SVG AND JSON FILES
# =====================================================

def write(d):

    paths = [

        ROOT / "assets",

        ROOT / "docs" / "assets"

    ]

    for path in paths:

        path.mkdir(
            parents=True,
            exist_ok=True
        )

        (
            path / "contribution-dashboard.svg"
        ).write_text(

            svg(d),

            encoding="utf-8"

        )

        (
            path / "contribution-data.json"
        ).write_text(

            json.dumps(
                d or {"updated": None},
                indent=2
            ),

            encoding="utf-8"

        )


# =====================================================
# MAIN EXECUTION
# =====================================================

if __name__ == "__main__":

    import sys

    if "--placeholder" in sys.argv:

        write(None)

    else:

        data = collect()

        write(data)

        print(
            "Lifetime GitHub analytics updated successfully."
        )

        print(
            "Lifetime contributions:",
            data["all_time_contributions"]
        )

        print(
            "Lifetime commits:",
            data["commits"]
        )

        print(
            "Longest streak:",
            data["longest_streak"]
        )

        print(
            "Last 365 days:",
            data["annual_contributions"]
        )
