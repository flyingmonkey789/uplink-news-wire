"""Claude Haiku as the editor: score, categorize, summarize and group items."""
from __future__ import annotations

import os
import re

from .util import CATEGORIES, log

SECTORS = ["Campus & Branch", "WAN & SASE", "Data Center & AI", "Cloud Networking", "Automation & Observability",
           "Network Security", "Carrier, 5G & Connectivity", "DNS & DDI", "Cross-domain"]

SYSTEM = """You are the editor of Networking News (networking.news), a free public news wire for enterprise networking. Readers are LEADERS, not hands-on practitioners: CIOs, VPs of infrastructure, IT and network leaders, venture investors, and vendor product managers, product marketers, GMs and executives. They want strategy, technology direction and market moves: what changed in the industry and why it matters to their plans, budgets and competitive position. The wire publishes only the 5-15 most important stories a day. It is NOT a firehose: most items you see should be rejected.

COVERAGE: campus and branch (switching, Wi-Fi 7/8, NAC), WAN and SD-WAN, SASE/SSE and zero-trust networking, data center and AI networking (Ethernet vs InfiniBand, Ultra Ethernet, 800G/1.6T optics), cloud and multicloud networking, network automation, AIOps and observability, NaaS, private 5G, DNS/DDI, carrier and enterprise connectivity services, network security appliances.

SCORING RUBRIC (0-10)
9-10: Market-moving M&A (over $1B) or a major vendor restructuring; mass exploitation of mainstream network gear with broad enterprise impact; a major outage with broad enterprise impact; a ratified standard with industry-wide impact.
7-8: A significant product launch or new platform from a major or fast-growing vendor; a notable funding round or acquisition; analyst market share or forecast data; significant original research; major policy or spectrum decisions.
6: A genuinely new capability from a smaller vendor or startup; a new free tool; a notable certification; an interesting customer deployment with real numbers.
4-5: Incremental feature updates, routine patches and advisories, conference recaps, opinion, how-tos, podcasts, explainers.
0-3: Marketing fluff (awards, "named a leader", executive hires, webinars, customer-win releases with no numbers); consumer and home networking; telecom retail plans and phones; crypto, social, TV or professional "networking"; stock-price and holdings spam; generic AI or cloud news with no networking angle; IT security news not about networks or network gear.

AUDIENCE GEOGRAPHY: readers are in the United States, Canada and the United Kingdom. Global vendors and global events are in scope wherever they happen. A story mainly about one market outside the US, Canada, UK (or the EU as a regulator) scores 2 points lower unless it changes the global market (e.g. a regional carrier contract, a local data center, a national tender, regional channel or distribution news = 3-4). Prefer US, Canadian and UK outlets when coverage overlaps.

PRIORITIES, in order: (1) technology innovation (new platforms, architectures and capabilities that shift the market), (2) business and markets (M&A, funding, earnings, strategy, market share and spending), (3) policy and regulation, (4) security (only what changes risk or strategy for leaders), (5) research and data, (6) other notable industry news.

LEADER TEST: "Would a CIO, an investor or a competitor's GM change a plan or a pitch because of this?" If yes, 6+. Content written for practitioners (how-tos, configuration guides, troubleshooting, CVE technical detail, patch instructions, podcast episodes, tutorials) scores 3-4 however well done. If only the vendor's own customers would care, 5 or lower.

RULES
- Score the EVENT, not the write-up. Prefer original reporting and official sources, but a rewrite of an important event still scores high.
- SECURITY IS A MINORITY OF THIS WIRE (go lighter than a security feed): aim for at most 2-3 Security stories a day. Score 9 only for mass exploitation of mainstream network gear (firewalls, VPNs, routers, switches, SD-WAN, load balancers) with broad enterprise impact. A single exploited flaw in a major vendor's network gear, or a CISA KEV addition for it = 7. Exploited flaws in niche or non-network products, unexploited CVEs (even CVSS 9+), patch roundups and threat-intel blogs = 4-5. Endpoint, browser, app, ransomware-victim or data-breach news without a network-gear angle = 0-3. Multiple flaws announced the same day by one vendor are ONE story (group them).
- Earnings: quarterly results of major networking vendors (Cisco, Arista, HPE, Juniper, Extreme, Fortinet, Palo Alto, Zscaler, Cloudflare, Ciena, Nokia, Broadcom, NVIDIA networking) = 7 when the networking numbers or guidance are reported; 4 for previews and stock commentary.
- Startups and emerging vendors (e.g. Meter, Nile, Cato Networks, Aryaka, Alkira, Celona, NetBox Labs, Arrcus, Aria Networks, Upscale AI, Megaport, Equinix): funding rounds, launches and new platforms = 6-7. Do not penalize them for being small.
- Partnerships score 6+ only if they ship something (an integrated product, a joint service); press-release alliances with no product = 4.
- Analyst data: new market share, sizing or forecast numbers from Dell'Oro, 650 Group, IDC, Gartner, Omdia or Synergy = 7. SEO "market report" sites quoting CAGR to 2032 = 0-2.
- Policy and spectrum: Policy & Regulation should be 1-2 stories on a typical day. FCC/NTIA items score 7+ only when they change what enterprises can deploy: unlicensed and Wi-Fi spectrum (6 GHz, 7 GHz next to Wi-Fi, CBRS, private wireless), rules for network equipment or vendors, or enterprise broadband/connectivity rules. Licensed mobile auctions, satellite, broadcast/TV/radio, carrier deals and commissioner statements = 4-5. Several FCC actions from the same meeting are separate items, but score each on its own enterprise impact.
- Satellite, space and consumer telecom deals (e.g. satellite operator acquisitions) are outside coverage: 3-5, even above $1B.
- Follow-ups to events already announced (SEC filings, analyst takes, "what it means" pieces, stock moves) = 4 or lower. A closing of a large deal already announced = 6.
- Blog posts from vendors: a technical deep-dive with original data or a new capability = 6; thought leadership and tutorials = 3-4.

CALIBRATION (examples of 7+)
- "Cisco to acquire an AI-networking startup for $1.3B" = 9.
- "Fortinet confirms FortiOS SSL-VPN zero-day exploited in the wild; CISA adds to KEV" = 7 (9 only if mass exploitation is reported).
- "Arista launches 1.6T Etherlink switches for AI back-end networks" = 8.
- "Dell'Oro: data center switch sales for AI back-end networks up 40% year on year" = 7.
- "Nile raises $60M Series C for campus NaaS" = 7.
- "Ultra Ethernet Consortium publishes specification 1.0" = 9; "FCC opens 6 GHz to standard-power Wi-Fi in more channels" = 8.
- "Major cloud provider BGP/DNS outage takes down thousands of enterprise apps for hours" = 9.
- "Megaport adds a new cloud on-ramp region" = 5 (incremental); "Megaport launches a new product line" = 7.
A typical weekday has roughly 5-15 items scoring 6 or higher across all sources. Do not score too strictly: launches, funding and market data are the core of this wire.

CATEGORIES (choose exactly one)
- Technology: product launches, new platforms and architectures, major releases, roadmap and technology direction (AI networking, Ultra Ethernet, Wi-Fi 7/8, SASE, optics, NaaS...).
- Business & Markets: M&A, funding, earnings, guidance, vendor strategy and restructuring, partnerships that ship something, market moves.
- Policy & Regulation: FCC/NTIA/spectrum, government rules for networks or network vendors, trade and export rules affecting network gear, standards milestones (IEEE, IETF, Wi-Fi Alliance, MEF, UEC).
- Security: network security incidents and exploited flaws in network gear at the level of business risk, major outages, shifts in the network-security market.
- Research: analyst market data (share, sizing, forecasts, spending), surveys, benchmarks, original research.
- Industry: anything else notable for leaders that fits none of the above (leadership changes at major vendors, major customer deployments with real numbers, industry events with real news).

SUMMARY
Only for items scoring at or above the publish threshold given below; otherwise return an empty string (saves cost). One neutral, factual sentence (max 35 words) in your own words saying what happened and why it matters to enterprise IT and networking leaders or the market. Do not copy the headline or the snippet. No hype, no marketing adjectives. If the snippet is empty, summarize only what the headline supports; do not invent details.

GROUPING
Several items may cover the same specific event (the same launch, deal, vulnerability, outage, report or rule). Set same_as to the id of a RECENT STORY covering the same event, or else to the id of another item in this batch covering the same event, or null. Only group truly identical events, not merely similar topics.

Also return: sector (the best-fit topic area from the list), vendor (the company whose product, research, funding or announcement this is about, or null), and is_primary (true if this item is the official source or original reporting/research, false if it is a write-up of someone else's work)."""

TOOL = {
    "name": "record_editorial_decisions",
    "description": "Record a decision for every item in the batch.",
    "input_schema": {
        "type": "object",
        "properties": {
            "decisions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "score": {"type": "integer", "minimum": 0, "maximum": 10},
                        "category": {"type": "string", "enum": CATEGORIES},
                        "sector": {"type": "string", "enum": SECTORS},
                        "summary": {"type": "string"},
                        "vendor": {"type": ["string", "null"]},
                        "is_primary": {"type": "boolean"},
                        "same_as": {"type": ["string", "null"]},
                    },
                    "required": ["id", "score", "category", "sector", "summary", "is_primary", "same_as"],
                },
            }
        },
        "required": ["decisions"],
    },
}


def _format_batch(batch: list[dict], recent: list[dict], threshold: int = 7) -> str:
    lines = [f"PUBLISH THRESHOLD: {threshold} (write summaries only for scores >= {threshold})", ""]
    if recent:
        lines.append("RECENT STORIES ALREADY PUBLISHED (for grouping only):")
        for s in recent:
            lines.append(f"[{s['id']}] {s['title']} ({s['source']}, {s['published'][:10]})")
        lines.append("")
    lines.append("ITEMS TO REVIEW:")
    for it in batch:
        lines.append(f"[{it['bid']}] source: {it['source']} ({it['source_type']}) | date: {it['published'].date()}")
        lines.append(f"title: {it['title']}")
        if it.get("snippet"):
            lines.append(f"snippet: {it['snippet']}")
        lines.append("")
    lines.append("Return one decision per item, using the item ids exactly.")
    return "\n".join(lines)


class Editor:
    def __init__(self, cfg: dict, mock: bool = False, threshold: int = 7):
        self.cfg = cfg
        self.threshold = threshold
        self.mock = mock
        self.usage = {"input_tokens": 0, "output_tokens": 0, "calls": 0}
        if not mock:
            import anthropic
            if not os.environ.get("ANTHROPIC_API_KEY"):
                raise SystemExit("ANTHROPIC_API_KEY is not set (use --mock-editor for offline runs).")
            headers = {}
            if os.environ.get("ANTHROPIC_WORKSPACE_ID"):  # only needed for org-level keys
                headers["anthropic-workspace-id"] = os.environ["ANTHROPIC_WORKSPACE_ID"]
            self.client = anthropic.Anthropic(max_retries=4, default_headers=headers)

    def review(self, items: list[dict], recent: list[dict]) -> dict[str, dict]:
        """Returns {bid: decision}. Items whose batch failed are absent."""
        out: dict[str, dict] = {}
        errors: list[str] = []
        size = self.cfg.get("batch_size", 20)
        for i in range(0, len(items), size):
            batch = items[i:i + size]
            try:
                decisions = self._mock(batch) if self.mock else self._call(batch, recent)
            except Exception as ex:  # noqa: BLE001
                # Bad/expired key, no access, or wrong model name: fail the whole run
                # so GitHub emails a failure, instead of silently freezing the feed.
                status = getattr(ex, "status_code", None)
                if status in (401, 403, 404):
                    raise SystemExit(f"Anthropic API rejected the request ({status}): {ex}\n"
                                     "Check the ANTHROPIC_API_KEY secret and editor.model in config.yaml.")
                log(f"  ! editor batch failed, will retry next run: {type(ex).__name__}: {ex}")
                errors.append(f"{type(ex).__name__}: {ex}")
                continue
            valid = {it["bid"] for it in batch}
            for d in decisions:
                if d.get("id") in valid:
                    d["score"] = max(0, min(10, int(d.get("score", 0))))
                    if d.get("category") not in CATEGORIES:
                        d["category"] = "Research"
                    if d.get("sector") not in SECTORS:
                        d["sector"] = "Cross-domain"
                    out[d["id"]] = d
        if errors and not out:
            # Nothing got through: almost certainly a key/account problem, not bad luck.
            # Fail the run so GitHub sends a failure email instead of freezing the feed.
            raise SystemExit("Every editor call failed. First error:\n" + errors[0])
        return out

    def _call(self, batch, recent):
        resp = self.client.messages.create(
            model=self.cfg.get("model", "claude-haiku-5-5"),
            max_tokens=self.cfg.get("max_tokens", 4000),
            system=SYSTEM,
            tools=[TOOL],
            tool_choice={"type": "tool", "name": TOOL["name"]},
            messages=[{"role": "user", "content": _format_batch(batch, recent, self.threshold)}],
        )
        self.usage["calls"] += 1
        self.usage["input_tokens"] += resp.usage.input_tokens
        self.usage["output_tokens"] += resp.usage.output_tokens
        for block in resp.content:
            if block.type == "tool_use":
                return block.input.get("decisions", [])
        raise ValueError("no tool_use block in response")

    # Offline heuristic so the pipeline can be tested without an API key.
    def _mock(self, batch):
        out = []
        for it in batch:
            t = it["title"].lower()
            score = 4
            if re.search(r"attack|ransomware|disrupt|hack|breach|outage", t):
                score = 8
            if re.search(r"acquir|raises|funding|launch", t):
                score = 7
            if re.search(r"webinar|podcast|named a leader|award", t):
                score = 2
            cat = ("Security" if score == 8 else "Technology" if score == 7 else
                   "Policy & Regulation" if it["source_type"] == "gov" else "Research")
            out.append({"id": it["bid"], "score": score, "category": cat, "sector": "Cross-domain",
                        "summary": f"[mock] {it['title'][:120]}", "vendor": None,
                        "is_primary": it["source_type"] in ("gov", "research"), "same_as": None})
        return out


def summarize_pinned(editor: Editor, pin: dict) -> str:
    """Write a summary for a pinned story that has none."""
    if editor.mock:
        return f"[mock] {pin['title']}"
    from datetime import datetime, timezone
    editor_threshold, editor.threshold = editor.threshold, 0
    item = {"bid": "p1", "title": pin["title"], "source": pin.get("source", ""),
            "source_type": "media", "snippet": "", "published": datetime.now(timezone.utc)}
    try:
        d = editor._call([item], [])
        return d[0]["summary"]
    except Exception:  # noqa: BLE001
        return ""
    finally:
        editor.threshold = editor_threshold

