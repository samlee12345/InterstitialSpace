import re
import sys
from playwright.sync_api import sync_playwright, expect

BASE = "http://localhost:8099/InterstitialSpace/#"
errors = []

def run():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        # Map tiles come from OpenStreetMap; serve a blank tile so tests run offline and stay deterministic.
        blank_png = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63f8ffff3f0005fe02fea7d6a4c50000000049454e44ae426082")
        pg.route("**/tile.openstreetmap.org/**", lambda route: route.fulfill(status=200, content_type="image/png", body=blank_png))
        pg.route("**/server.arcgisonline.com/**", lambda route: route.fulfill(status=200, content_type="image/png", body=blank_png))   # round 48: Esri fallback tiles
        pg.route("**/upload.wikimedia.org/**", lambda route: route.fulfill(status=200, content_type="image/png", body=blank_png))   # round 48: Commons photos
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e} @ {pg.url} :: {(e.stack or '')[:300]}"))
        pg.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)
        pg.set_default_timeout(6000)
        # Visitors see "What is an interstitial space?" on the landing page; close it whenever it shows.
        pg.add_locator_handler(pg.get_by_role("dialog", name="What is an interstitial space?"),
                               lambda d: d.get_by_role("button", name="Explore the map").click())

        ACCOUNT = {"Portfolio", "Earnings", "My purchases", "Contributions", "Points & membership", "Profile", "Waiting for review", "Flag queue", "Host a contest"}
        def nav(name):
            if name in ACCOUNT:
                pg.locator(".header .menu-wrap").last.get_by_role("button").click()
            pg.get_by_role("navigation").get_by_role("link", name=name, exact=True).first.click()
        def panel(open_):
            is_open = pg.locator(".demo-drawer").count() > 0
            if open_ and not is_open: pg.locator(".demo-pill").click()
            if open_ and pg.locator("#demo-tab-pages[aria-selected='true']").count() == 0: pg.locator("#demo-tab-pages").click()   # role and page buttons live in Pages
            if not open_ and is_open: pg.locator(".demo-drawer").get_by_role("button", name="Close", exact=True).click()
        def view(page, label):
            panel(True)
            pg.locator(".demo-drawer li", has=pg.locator(".demo-page", has_text=page)).locator(".demo-view", has_text=label).click()
            panel(False)
        def walk_action(pattern, close=False):   # round 53: quick-fill buttons in Demo controls › Walkthrough › On this page
            if pg.locator(".demo-drawer").count() == 0: pg.locator(".demo-pill").click()
            pg.locator("#demo-tab-walkthrough").click()
            pg.locator(".demo-page-actions").get_by_role("button", name=re.compile(pattern)).click()
            if close: pg.locator(".demo-drawer").get_by_role("button", name="Close", exact=True).click()
        def role(name):
            panel(True)
            pg.locator(".demo-role", has_text=name).click()
            panel(False)
        def step(msg):
            print("ok:", msg)

        def tab(name):
            pg.get_by_role("tab", name=name).click()
        def approve_ticks(box):   # round 44: the two required qualities and both fit checks make a yes
            for t in ["Sits between primary zones", "Not a primary destination", "The location and the drawn area match the photos", "It isn’t already on the platform"]:
                box.locator("label.check-line", has_text=t).locator("input").check()
        def open_space(name):
            nav("Browse spaces")
            pg.locator("a.card", has_text=name).click()

        # 1. upload redesign, from the one-page space
        pg.goto(BASE + "/")
        nav("Browse spaces")
        expect(pg.locator("a.card").first).to_contain_text("Badi Chaupar")   # most votes first
        expect(pg.locator("a.card", has_text="No. 1 by votes")).to_have_count(0)
        pg.locator(".segment", has_text="Approved").click()
        expect(pg.locator("main a.card")).to_have_count(11)   # 9 + the Jawahar Kala Kendra kund (round 22) + its gallery (round 25)
        expect(pg.get_by_text("11 spaces")).to_be_visible()
        pg.locator(".segment", has_text="All").click()
        expect(pg.locator("main a.card")).to_have_count(18)
        expect(pg.locator("a.pin")).to_have_count(18)
        expect(pg.locator("a.pin", has_text="57")).to_have_count(0)      # plain pins, no numbers
        pg.screenshot(path="/home/claude/shot_browse.png")
        pg.locator("a.card", has_text="Gateway niche").click()
        tab("Redesigns (0)")
        pg.locator(".tabpanel").get_by_role("link", name="Upload redesign").click()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_text("Give the design a title.")).to_be_visible()
        pg.get_by_label("Title").fill("Tea seller's niche with a bench")
        pg.get_by_label("Description").fill("A stone bench and an awning so the niche works for the morning tea stall.")
        pg.get_by_role("button", name=re.compile("Add sample file")).last.click()
        expect(pg.locator(".files li")).to_have_count(2)
        pg.locator("input[type=file]").set_input_files([{"name": "boards.pdf", "mimeType": "application/pdf", "buffer": b"x"}])
        expect(pg.get_by_text("Not added: boards.pdf")).to_be_visible()     # CAD and model files only
        pg.get_by_role("button", name="Continue").click()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_text("Choose the measurement units.")).to_be_visible()
        expect(pg.get_by_text("Read the terms and confirm them")).to_be_visible()
        expect(pg.get_by_role("checkbox", name="Drawings are scaled")).to_have_count(0)
        expect(pg.get_by_text("Intervention scope")).to_have_count(0)
        expect(pg.get_by_role("heading", name="Terms and conditions")).to_be_visible()
        expect(pg.get_by_text("You keep full copyright.")).to_be_visible()
        pg.locator(".chip", has_text="Metric").click()
        pg.get_by_role("checkbox", name="I have read and agree to these terms").check()
        pg.screenshot(path="/home/claude/r10_details.png", full_page=True)
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_role("heading", name="Permissions and price")).to_be_visible()
        pg.screenshot(path="/home/claude/r8_price.png", full_page=True)
        c0 = pg.evaluate("window.__confetti || 0")
        pg.get_by_role("button", name="Publish").click()
        expect(pg.locator(".banner .notice-title", has_text="Redesign published")).to_be_visible()
        assert pg.evaluate("window.__confetti || 0") == c0 + 1   # round 38: confetti
        expect(pg.locator(".toast", has_text="+5 points")).to_be_visible()
        expect(pg.locator("a.card", has_text="Tea seller's niche")).to_be_visible()
        expect(pg.locator("a.card", has_text="Tea seller's niche").locator(".badge", has_text="Yours")).to_have_count(0)   # round 44: no Yours on redesign cards
        # round 38: once you've published one here, the button edits it
        expect(pg.get_by_role("link", name="Upload redesign")).to_have_count(0)
        expect(pg.locator(".tabpanel").get_by_role("button", name="Edit redesign")).to_be_visible()
        expect(pg.locator(".space-head").get_by_role("button", name="Edit redesign")).to_be_visible()
        pg.goto(BASE + "/space/s4?tab=redesigns")   # other spaces stay open the same week
        expect(pg.locator(".tabpanel").get_by_role("link", name="Upload redesign")).to_be_visible()
        pg.go_back()
        pg.screenshot(path="/home/claude/shot_space_banner.png", full_page=True)
        pg.go_back()
        expect(pg.get_by_role("heading", name="Upload a redesign")).to_have_count(0)   # Back does not reopen the form
        pg.go_forward()
        expect(pg.locator(".tabpanel").get_by_role("button", name="Edit redesign")).to_be_visible()
        nav("Portfolio")
        expect(pg.get_by_text("Tea seller's niche with a bench")).to_be_visible()
        expect(pg.get_by_role("link", name="View public page")).to_have_count(0)
        expect(pg.locator("main").get_by_role("link", name="Earnings")).to_have_count(0)
        diag = pg.locator("li", has=pg.locator(".badge", has_text="Spatial diagram"))
        expect(diag.locator(".imgbox")).to_have_count(1)
        expect(diag).to_contain_text("Files: plan.dwg")
        entry = pg.locator("li", has=pg.locator(".badge", has_text="Contest entry")).filter(has_text="Threshold shade")
        expect(entry).to_contain_text("Metric")
        expect(entry.locator(".badge", has_text="Not selected")).to_have_count(1)
        pg.screenshot(path="/home/claude/r9_portfolio.png", full_page=True)
        nav("Architect ranking")
        expect(pg.locator("tr", has_text="Architect A (you)").locator("td").nth(2)).to_have_text("4")
        step("upload redesign -> banner on space, Yours badge, weekly limit, portfolio, ranking")

        # 2. Base Library (round 32): AI-made diagrams and model, free; nothing to upload
        open_space("Gateway niche")
        tab(re.compile("^Base Library"))
        expect(pg.get_by_role("link", name=re.compile("Upload spatial diagram"))).to_have_count(0)
        expect(pg.get_by_text("Free for anyone to download and use")).to_be_visible()
        pg.goto(BASE + "/space/s2?tab=library")
        pg.get_by_role("button", name="Download diagram (free)").first.click()
        expect(pg.locator(".toast", has_text="Downloaded the spatial diagram")).to_be_visible()
        pg.get_by_role("button", name="Download 3D model (free)").click()
        expect(pg.locator(".toast", has_text="Downloaded the 3D model")).to_be_visible()
        pg.goto(BASE + "/space/s2?tab=diagram")   # old links open the Base Library
        expect(pg.get_by_role("tab", name=re.compile("^Base Library"))).to_have_attribute("aria-selected", "true")
        step("Base Library: AI diagrams and 3D model, free downloads, no uploads")

        # 3. full rights by agreement, then buy with a failed payment first
        open_space("Gateway threshold, Jaipur Darwaza (east side)")
        tab("Redesigns (1)")
        pg.locator("a.card", has_text="Threshold benches").click()
        pg.get_by_text("Full design rights (agencies)").click()
        expect(pg.locator("aside .display")).to_have_text("$X,XXX")      # a set price for full rights
        pg.get_by_role("checkbox", name="Connect me with the architect to build the space").check()
        pg.get_by_role("link", name="Continue to checkout").click()
        expect(pg).to_have_url(re.compile(r"rights=full&connect=1"))
        back = pg.get_by_role("link", name=re.compile("Back to listing"))
        assert back.bounding_box()["y"] < pg.get_by_role("heading", name="Checkout").bounding_box()["y"]   # back link is at the top
        expect(pg.locator(".summary")).to_contain_text("Full design rights")
        panel(True); pg.get_by_label("Make the next payment fail").check(); panel(False)
        pg.get_by_role("button", name="Pay $X,XXX").click()
        expect(pg.get_by_text("Enter the full card number.")).to_be_visible()
        expect(pg.get_by_text("Use MM / YY.")).to_be_visible()
        pg.get_by_label("Card number").fill("4242424242424242")
        expect(pg.get_by_label("Card number")).to_have_value("4242 4242 4242 4242")
        pg.locator(".demo-tray").get_by_role("button", name="Fill test card").click()
        pg.screenshot(path="/home/claude/shot_checkout.png", full_page=True)
        pg.get_by_role("button", name="Pay $X,XXX").click()
        expect(pg.get_by_role("heading", name="Payment failed — retry or change method")).to_be_visible()
        pg.get_by_role("button", name="Retry payment").click()
        expect(pg.get_by_role("heading", name="Purchase confirmed")).to_be_visible()
        expect(pg.get_by_text("Card ending 4242")).to_be_visible()
        expect(pg.locator(".toast", has_text="was notified in the platform and by email")).to_be_visible()
        expect(pg.get_by_text("Sent to the architect in the platform and by email")).to_be_visible()
        assert pg.locator(".alert").bounding_box()["width"] > 900                 # confirmation spans the page
        with pg.expect_download():
            pg.get_by_role("button", name="Download files").click()
        pg.get_by_role("link", name="Go to My purchases").click()
        expect(pg.get_by_text("Threshold benches and drinking water point")).to_be_visible()
        pg.get_by_role("button", name="Update to version 2").click()
        expect(pg.get_by_role("button", name="Update to version 2")).to_have_count(0)
        step("full rights at a set price + connect with architect; buy redesign (fail, retry), receipt, purchases, update")


        # 4. edit / unpublish
        nav("Portfolio")
        row = pg.locator("li", has_text="Badi Chaupar steps as evening seating")
        row.get_by_role("button", name="Edit").click()
        pg.get_by_label("Title").fill("Badi Chaupar steps as evening seating (revised)")
        pg.get_by_role("button", name="Save changes").click()
        expect(pg.get_by_text("Badi Chaupar steps as evening seating (revised)")).to_be_visible()
        row = pg.locator("li", has_text="Shaded rest ledges")
        row.get_by_role("button", name="Unpublish").click()
        pg.get_by_role("dialog").get_by_role("button", name="Unpublish").click()
        expect(pg.get_by_role("heading", name="Unpublished (1)")).to_be_visible()
        pg.goto(BASE + "/architect/u-a1")
        expect(pg.get_by_text("Shaded rest ledges")).to_have_count(0)
        step("edit and unpublish")

        # 5. contest: banner on the space page -> entry -> back on the space page
        open_space("Chand Pol Bazaar")
        tab("Contests (1)")
        expect(pg.get_by_role("heading", name="A shared space at Chand Pol Bazaar")).to_be_visible()
        expect(pg.locator(".competition-card").get_by_text("$2,500")).to_be_visible()   # round 40: competition card
        expect(pg.locator(".space-head .contest-box")).to_contain_text("A shared space at Chand Pol Bazaar")
        expect(pg.get_by_text("Redesigns submitted to this contest")).to_have_count(0)
        expect(pg.get_by_role("link", name="Contest details")).to_have_count(0)
        pg.locator(".competition-card h2 a").click()
        expect(pg.locator("aside .display")).to_have_text("$2,500")
        pg.screenshot(path="/home/claude/shot_contest.png")
        pg.go_back()
        pg.get_by_role("link", name="Submit an entry").click()
        expect(pg.get_by_role("heading", name="Submit a concept")).to_be_visible()      # round 1: light submission
        pg.get_by_label("Title").fill("Courtyard commons")
        pg.get_by_label("Statement").fill("Shade, seating and a tap, buildable in three phases.")
        walk_action("concept sheet", close=True)
        expect(pg.get_by_text("If you don’t win")).to_be_visible()
        expect(pg.get_by_text("can publish it in the Redesign Library")).to_be_visible()
        pg.get_by_role("button", name="Pay $25 and submit").click()                  # free architect pays the entry fee
        expect(pg.get_by_text("Agree to the contest terms to enter.")).to_be_visible()
        pg.get_by_role("checkbox", name="I have read and agree to these terms").check()
        pg.get_by_role("button", name="Pay $25 and submit").click()
        expect(pg.locator(".toast", has_text="Entry fee of $25 paid")).to_be_visible()
        expect(pg.locator("aside")).to_contain_text("You entered “Courtyard commons”")
        pg.goto(BASE + "/space/s2")
        tab("Contests (1)")
        expect(pg.locator(".contest-card .badge", has_text="You entered")).to_be_visible()
        expect(pg.get_by_role("link", name="Submit an entry")).to_have_count(0)
        pg.screenshot(path="/home/claude/shot_space_contest.png", full_page=True)
        # tabs only, six of them (Base Library replaced two, round 32); header layouts
        expect(pg.get_by_role("tab")).to_have_count(6)
        pg.get_by_role("tab", name=re.compile(r"^Experiences")).click()
        expect(pg.locator(".tabpanel h2:not(.visually-hidden)")).to_have_count(0)    # no repeated heading in tabs
        expect(pg.locator(".tabpanel").get_by_role("button", name="Vote")).to_have_count(0)   # voting lives in the header
        expect(pg.locator(".experience .points-badge, .experience .pts")).to_have_count(0)
        pg.get_by_role("tab", name="Experiences").focus()
        pg.keyboard.press("ArrowRight")
        expect(pg.get_by_role("tab", name=re.compile("^Base Library"))).to_be_focused()
        expect(pg.get_by_role("tab", name=re.compile("^Base Library"))).to_have_attribute("aria-selected", "true")
        expect(pg.locator(".space-head-portrait .space-head-photo")).to_be_visible()
        expect(pg.locator(".space-head .vote-line")).to_contain_text("want an upgrade")
        view("Space page", "photo strip")
        expect(pg.locator(".space-head-photos li")).to_have_count(6)
        pg.screenshot(path="/home/claude/r10_head_strip.png")
        view("Space page", "compact")
        expect(pg.locator(".space-head-compact .space-head-thumb")).to_be_visible()
        pg.screenshot(path="/home/claude/r10_head_compact.png")
        view("Space page", "portrait")
        step("contest banner, prize, entry -> space banner; layout switch")

        # 6. earnings + notifications that lead somewhere
        nav("Earnings")
        expect(pg.get_by_role("button", name="Request payout")).to_be_disabled()
        expect(pg.locator("#payout-when")).to_contain_text("when the financial year ends")   # hint shown on hover
        pg.get_by_role("button", name="Notifications").click()
        pg.locator(".menu a", has_text="Your concept “Courtyard commons”").click()
        expect(pg).to_have_url(BASE + "/contest/c1")
        pg.get_by_role("button", name="Notifications").click()
        pg.get_by_role("link", name="See all notifications").click()
        pg.locator("main a", has_text="You moved up to rank").click()
        expect(pg).to_have_url(BASE + "/ranking")
        step("earnings, payout, notifications link to pages")

        # ── simulated flows ──
        role("Visitor")
        open_space("Jantar Mantar")
        expect(pg.get_by_text("pts")).to_have_count(0)
        tab("Redesigns (1)")   # one of the two was unpublished above
        pg.get_by_role("button", name="See redesigns").click()
        pg.get_by_role("button", name="Not now").click()
        nav("Browse spaces")
        expect(pg.locator("a.card.faded")).to_have_count(8)   # 18 spaces, 10 shown to visitors
        pg.screenshot(path="/home/claude/shot_browse_limited.png")
        pg.locator("a.card", has_text="Jantar Mantar").click()
        pg.get_by_role("button", name="Add your experience").click()
        pg.get_by_role("dialog").get_by_role("button", name="Sign up").click()
        expect(pg.get_by_role("heading", name="Create a free account")).to_be_visible()
        pg.get_by_label("Name").fill("Test")
        pg.get_by_label("Email").fill("t@example.com")
        pg.get_by_label("Password").fill("password123")
        pg.get_by_role("button", name="Create account").click()
        expect(pg.get_by_role("heading", name="Jantar Mantar")).to_be_visible(timeout=8000)
        step("visitor -> teaser -> limited browse -> signup returns to the space")

        # For architects: professional and student verification
        role("Visitor")
        pg.goto(BASE + "/")
        expect(pg.locator(".header").get_by_role("link", name="For architects")).to_be_visible()
        expect(pg.locator(".header").get_by_role("link", name="Sign up")).to_have_count(0)
        pg.locator(".header").get_by_role("link", name="For architects").click()
        pg.screenshot(path="/home/claude/r8_architects.png", full_page=True)
        expect(pg.locator("main input[type=radio]")).to_have_count(0)                  # cards, no radios
        pg.locator(".path-card", has_text="I’m an architecture student").click()
        # student: Send code inline; code checks itself at 6 digits; Next disabled until then
        nxt = pg.locator(".flow-foot").get_by_role("button", name="Next")
        expect(nxt).to_be_disabled()
        pg.get_by_label("School email address").fill("sam@gmail.com")
        pg.get_by_role("button", name="Send code").click()
        expect(pg.get_by_text("Use your school email address")).to_be_visible()
        y0 = nxt.bounding_box()["y"]
        pg.get_by_label("School email address").fill("sam@parsons.edu")
        pg.get_by_role("button", name="Send code").click()
        pg.get_by_label("6-digit code we emailed you").fill("12345")
        expect(nxt).to_be_disabled()
        pg.get_by_label("6-digit code we emailed you").fill("123456")
        expect(pg.get_by_text("School email confirmed")).to_be_visible()
        expect(nxt).to_be_enabled()
        assert abs(nxt.bounding_box()["y"] - y0) < 1, "Next stays put as hints and errors come and go"
        nxt.click()
        expect(pg.get_by_text("Class registration for this term", exact=True)).to_be_visible()
        nxt.click()
        expect(pg.get_by_text("Upload your class registration for this term.")).to_be_visible()
        pg.get_by_role("button", name=re.compile("Add sample file")).last.click()
        nxt.click()
        expect(pg.get_by_label("Email")).to_have_value("sam@parsons.edu")
        pg.get_by_label("Full name").fill("Sam Lee")
        pg.get_by_label("Create password").fill("longenough1")
        pg.get_by_label("Confirm password").fill("different1")
        pg.get_by_role("button", name="Create student account").click()
        expect(pg.get_by_text("The passwords don’t match.")).to_be_visible()
        expect(pg.get_by_label("LinkedIn Optional")).to_be_visible()
        pg.screenshot(path="/home/claude/r14_student_account.png", full_page=True)
        pg.locator(".flow-foot").get_by_role("button", name="Back").click()
        pg.locator(".flow-foot").get_by_role("button", name="Back").click()
        pg.locator(".flow-foot").get_by_role("button", name="Back").click()
        pg.locator(".path-card", has_text="I’m an architect").first.click()
        expect(pg.get_by_text("Are you licensed?")).to_be_visible()
        pg.locator(".path-card", has_text="Licence pending").click()
        expect(pg.get_by_text("Step 1 of 3:")).to_be_visible()
        pg.get_by_role("button", name="Next").click()
        expect(pg.get_by_text("Add your graduation year and upload your diploma.")).to_be_visible()
        pg.get_by_label("Year of graduation").fill("2023")
        pg.get_by_role("button", name=re.compile("Add sample file")).last.click()
        pg.get_by_role("button", name="Next").click()
        expect(pg.get_by_label("Application or exam number Optional")).to_be_visible()
        pg.screenshot(path="/home/claude/r10_pending.png", full_page=True)
        expect(pg.get_by_role("button", name="Skip for now")).to_be_visible()
        pg.locator(".flow-foot").get_by_role("button", name="Back").click()
        pg.locator(".flow-foot").get_by_role("button", name="Back").click()
        pg.locator(".path-card", has_text="Licensed").first.click()
        expect(pg.get_by_text("Step 1 of 4:")).to_be_visible()
        pg.screenshot(path="/home/claude/r10_licensed.png", full_page=True)
        step("for architects: architect -> licensed / licence pending (diploma, optional number); student")

        role("Community member")
        pg.locator(".header .menu-wrap").last.get_by_role("button").click()
        expect(pg.get_by_role("navigation").get_by_role("link", name="Create new space")).to_have_count(0)
        pg.keyboard.press("Escape")
        view("Create new space", "A: Nearby spaces in the questionnaire")   # D is the default since round 13
        pg.goto(BASE + "/space/new")
        expect(pg.get_by_text("Step 1 of 4:")).to_be_visible()
        expect(pg.get_by_role("button", name="Remove last")).to_have_count(0)
        for _ in range(3): pg.get_by_role("button", name="Add photos").click()
        pg.locator(".photo-tile").nth(1).hover()
        pg.get_by_role("button", name="Delete photo 2").click()
        expect(pg.locator(".photo-tile")).to_have_count(2)
        expect(pg.get_by_text("Location found in your photos")).to_be_visible()
        acts = pg.locator(".form-actions .btn")
        expect(acts.last).to_have_text("Continue")                                      # primary on the right
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_text("Step 2 of 4:")).to_be_visible()
        expect(pg.locator(".area-handle")).to_have_count(4)
        pg.get_by_role("button", name="Zoom in").click()
        pg.get_by_role("button", name="Zoom out").click()
        pg.get_by_role("button", name="Zoom out").click()
        expect(pg.locator(".area-svg .area-other").first).to_be_attached()             # other spaces' areas are drawn
        count = lambda: int(re.search(r"(\d+) documented spaces? overlap", pg.locator(".area-map + p").inner_text()).group(1))
        before = count()
        for i in (1, 2):
            pg.locator(".area-handle").nth(i).focus()
            for _ in range(8): pg.keyboard.press("Shift+ArrowRight")
        assert count() >= before, "a bigger area overlaps at least as many spaces"
        pg.screenshot(path="/home/claude/r8_area.png")
        pg.locator(".segment", has_text="Circle").click()
        expect(pg.locator(".area-handle")).to_have_count(1)
        pg.locator(".segment", has_text="Four corners").click()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_role("heading", name="Is it one of these nearby spaces?")).to_be_visible()
        expect(pg.locator(".relation").first).to_be_visible()
        link = pg.locator(".relation a", has_text="Gateway threshold, Jaipur Darwaza (east side)")
        expect(link).to_have_attribute("target", "_blank")
        pg.locator(".relation", has_text="Gateway threshold, Jaipur Darwaza (east side)").locator(".chip", has_text="My new space is inside it").click()
        pg.locator(".relation", has_text="Chai stall steps").locator(".chip", has_text="It is inside my new space").click()
        expect(pg.get_by_text("Fields marked * are required.")).to_be_visible()
        pg.screenshot(path="/home/claude/r7_questionnaire.png", full_page=True)
        pg.get_by_role("button", name="Review").click()
        expect(pg.get_by_text("Fill in the fields marked *")).to_be_visible()
        pg.get_by_label("Name of the space").fill("Steps beside the tea stall")
        pg.get_by_label("How did it feel to be there?").fill("Busy, friendly")
        pg.get_by_role("button", name="Review").click()
        c0 = pg.evaluate("window.__confetti || 0")
        pg.get_by_role("button", name="Submit space").click()
        expect(pg.locator(".banner .notice-title", has_text="Survey submitted")).to_be_visible()     # round 46 wording
        expect(pg.locator(".banner")).to_contain_text(re.compile(r"\(SP-\d{4}\) is waiting for review"))
        assert pg.evaluate("window.__confetti || 0") == c0 + 1   # round 38: confetti
        expect(pg.locator(".space-head h1")).to_have_text("Steps beside the tea stall")
        expect(pg.locator(".space-head")).to_contain_text("Part of Gateway threshold, Jaipur Darwaza (east side)")
        expect(pg.get_by_text("Pending approval:")).to_be_visible()
        tab("Connected spaces (2)")
        expect(pg.get_by_role("heading", name="Spaces within this one (1)")).to_be_visible()
        tab("Experiences (1)")
        expect(pg.get_by_role("button", name="Update your experience")).to_be_visible()   # the uploader's first experience counts
        pg.goto(BASE + "/space/s9")    # a space this member hasn't posted on yet
        expect(pg.locator(".vote-line")).to_contain_text("50% want an upgrade")      # 4 of 8 ratings
        expect(pg.get_by_role("button", name="Vote to redesign")).to_have_count(0)   # votes come from experiences
        pg.locator(".space-head").get_by_role("button", name="Add your experience").click()
        dlg = pg.get_by_role("dialog", name="Add your experience")
        expect(dlg.get_by_text("Are you at")).to_be_visible()
        dlg.get_by_role("button", name="I’m not there: continue").click()
        expect(dlg.get_by_text("You’ll earn half points")).to_be_visible()
        dlg.get_by_role("button", name="Continue").click()
        expect(dlg.get_by_text("Say something about the space first.")).to_be_visible()
        dlg.get_by_label("Comments").fill("I pass here daily.")
        dlg.get_by_role("button", name="Take a photo").click()
        dlg.get_by_role("button", name="Continue").click()
        expect(dlg.get_by_text("What needs fixing most?")).to_be_visible()
        dlg.locator(".chip", has_text="Busy").click()
        dlg.locator(".chip", has_text="Too hot").click()
        dlg.locator(".chip", has_text="Some difficulty").click()
        dlg.get_by_role("button", name="Continue").click()
        expect(dlg.get_by_text("Choose what needs fixing most")).to_be_visible()
        dlg.get_by_role("radio", name="Shade", exact=True).check(force=True)
        dlg.get_by_role("button", name="Continue").click()
        expect(dlg.get_by_text("Step 4 of 4:")).to_be_visible()
        dlg.get_by_role("button", name="Post experience").click()
        expect(dlg.get_by_text("Choose a number from 0 to 10.")).to_be_visible()
        dlg.locator(".scale-step", has_text="3").click()
        expect(dlg.get_by_text("Why should it be redesigned?")).to_have_count(0)
        dlg.locator(".scale-step", has_text="8").click()
        expect(dlg.get_by_text("Why should it be redesigned?")).to_be_visible()
        dlg.get_by_role("button", name="Post experience").click()
        expect(dlg.get_by_text("Say why it needs a redesign")).to_be_visible()
        dlg.locator(".chip", has_text="Unsafe").click()
        dlg.locator(".chip", has_text="Underutilized").click()
        pg.screenshot(path="/home/claude/r10_redesign_step.png")
        c0 = pg.evaluate("window.__confetti || 0")
        dlg.get_by_role("button", name="Post experience").click()
        expect(pg.get_by_role("dialog")).to_have_count(0)
        expect(pg.locator(".banner .notice-title", has_text="Experience posted")).to_be_visible()
        assert pg.evaluate("window.__confetti || 0") == c0 + 1   # round 38: confetti on the first post
        expect(pg.locator(".toast", has_text=re.compile(r"\+0\.125 (ghost )?points"))).to_be_visible()
        expect(pg.locator(".vote-line")).to_contain_text("56% want an upgrade")            # 8/10 counts as a vote: 5 of 9
        exp = pg.locator("li.experience", has_text="I pass here daily.")
        expect(exp.locator(".exp-answers div", has_text="Needs fixing most")).to_contain_text("Shade")
        expect(exp.locator(".obs-text")).to_contain_text("I pass here daily.")   # round 40: the comment leads
        need = pg.locator("li", has_text="I pass here daily.").locator(".need-rating")   # round 40: rating replaces the badge
        expect(need).to_contain_text("Redesign need 8/10")
        expect(need).to_contain_text("unsafe, underutilized")
        # one experience per person: the button now updates it
        pg.get_by_role("button", name="Update your experience").click()
        dlg = pg.get_by_role("dialog", name="Update your experience")
        dlg.get_by_role("button", name="I’m not there: continue").click()
        expect(dlg.get_by_label("Comments")).to_have_value("I pass here daily.")
        dlg.get_by_label("Comments").fill("I pass here daily, mostly at dusk.")
        dlg.get_by_role("button", name="Continue").click()
        dlg.get_by_role("button", name="Continue").click()
        dlg.get_by_role("button", name="Update experience").click()
        expect(pg.locator(".banner .notice-title", has_text="Experience updated")).to_be_visible()
        expect(pg.locator(".experience", has_text="mostly at dusk")).to_have_count(1)
        expect(pg.locator(".experience", has_text="I pass here daily")).to_have_count(1)    # replaced, not added
        expect(pg.locator("li", has_text="mostly at dusk").locator(".exp-answers")).to_contain_text("How it feelsBusy")
        expect(pg.locator("li", has_text="mostly at dusk").locator(".exp-answers")).to_contain_text("SensesToo hot")
        expect(pg.locator("li", has_text="mostly at dusk").locator(".badge", has_text="Yours")).to_be_visible()
        pg.screenshot(path="/home/claude/shot_snack.png")
        nav("Points & membership"); nav("Co-op")
        pg.get_by_role("button", name="Vote yes").click()
        nav("Contributions")
        expect(pg.locator("main")).to_contain_text("Steps beside the tea stall")
        nav("Profile")
        expect(pg.get_by_role("button", name="Delete account")).to_be_visible()
        step("community: create space, experience with photo, vote, points, co-op")

        role("Moderator")
        nav("Waiting for review")
        expect(pg.locator("table").get_by_text("Tripolia Gate")).to_have_count(1)      # listed without a diagram
        expect(pg.locator("table").get_by_text("Steps beside the tea stall")).to_have_count(1)   # new spaces go straight onto the list
        pg.get_by_label("City").select_option("Jaipur")
        expect(pg.locator("table tbody tr").first).to_be_visible()
        pg.screenshot(path="/home/claude/r10_approvals.png", full_page=True)
        expect(pg.locator("thead")).not_to_contain_text("Photos")
        expect(pg.locator("thead")).to_contain_text("Contributor")
        pg.locator("tr", has_text="Jaleb Chowk").get_by_role("link", name="Review").click()
        expect(pg.get_by_role("link", name="Back to the list")).to_have_count(0)
        expect(pg.locator(".review-photos .imgbox")).to_have_count(4)              # four photos, not all
        expect(pg.locator(".area-map-static")).to_be_visible()                      # location and drawn area
        aside = pg.locator(".review-aside")
        expect(aside.get_by_text("Does it qualify as an interstitial space?")).to_be_visible()
        expect(aside.locator("label.check-line")).to_have_count(11)               # round 44: 9 qualities + 2 fit checks
        expect(aside.get_by_text("Is it right for reSPACE?")).to_be_visible()
        expect(aside.get_by_text("Check before you vote")).to_have_count(0)
        expect(aside.get_by_text("It is open to the public")).to_have_count(0)
        expect(aside.locator(".review-notes")).to_be_visible()                     # reviewers' notes in the right panel
        aside.locator("label.check-line", has_text="Sits between primary zones").locator("input").check()
        expect(aside.locator(".review-outcome")).to_contain_text("Your vote: no")   # one required box isn't enough
        aside.get_by_role("button", name="Submit vote: decline").click()
        expect(aside.get_by_text("This counts as a no: say why")).to_be_visible()
        approve_ticks(aside)
        expect(aside.locator(".review-outcome")).to_contain_text("yes, it qualifies")
        aside.get_by_role("button", name="Submit vote: approve").click()
        expect(aside.get_by_text(re.compile(r"^Approved: \d+ of \d+ reviewers said yes\.$"))).to_be_visible()
        # edit the vote: back to pending
        aside.get_by_role("button", name="Edit your vote").click()
        aside.locator("label.check-line", has_text="Not a primary destination").locator("input").uncheck()
        aside.get_by_label("Reason (public)").fill("On a second look the area covers the whole lane, not the passage.")
        aside.get_by_role("button", name="Submit vote: decline").click()
        expect(pg.locator(".toast", has_text="Your vote was changed")).to_be_visible()
        expect(aside.get_by_text("You voted no")).to_be_visible()
        expect(pg.get_by_text(re.compile(r"^Approved: \d+ of \d+ reviewers said yes\.$"))).to_have_count(0)
        expect(pg.locator("li", has_text="On a second look")).to_be_visible()      # other reviewers see it
        pg.screenshot(path="/home/claude/r11_review.png", full_page=True)
        # overlapping spaces; decline and move contributions to the existing space
        nav("Waiting for review")
        pg.locator("tr", has_text="Stepwell side steps").get_by_role("link", name="Review").click()
        expect(pg.locator("section", has_text="Overlapping spaces").get_by_role("link", name=re.compile("Stepwell terrace"))).to_be_visible()
        aside.get_by_label("Reason (public)").fill("These are the side steps of the stepwell terrace.")
        aside.get_by_label("Alternative: it’s part of an existing space").select_option("s5")
        aside.get_by_role("button", name="Decline and move contributions").click()
        expect(pg.locator(".toast", has_text="contributions moved to Stepwell terrace")).to_be_visible()
        pg.goto(BASE + "/space/s12")
        expect(pg.get_by_text("Declined: this is part of")).to_be_visible()
        # reviewers' notes on Gateway niche
        pg.goto(BASE + "/moderation/s8")
        expect(pg.locator("section", has_text="Reviewers’ notes")).to_contain_text("The drawn area runs into the east gate")
        pg.get_by_label("Add a note for other reviewers").fill("Agree it is inside the gate.")
        pg.get_by_role("button", name="Add note").click()
        expect(pg.locator("section", has_text="Reviewers’ notes")).to_contain_text("Agree it is inside the gate.")
        expect(pg.locator("section", has_text="Overlapping spaces").get_by_role("link", name=re.compile("Gateway threshold, Jaipur Darwaza"))).to_be_visible()
        pg.screenshot(path="/home/claude/r11_review_s8.png", full_page=True)
        nav("Flag queue")
        pg.get_by_role("button", name="Verify report").first.click()
        pg.get_by_role("button", name="Report is correct: take down").click()
        # reported update: confirm -> everything archived, counts reset
        nav("Waiting for review")
        upd = pg.locator("tr", has_text="Reported update").first   # round 31: in the main list
        expect(upd).to_be_visible()
        upd.get_by_role("link", name="Review").click()
        expect(pg.get_by_text("The municipality paved the courtyard")).to_be_visible()
        pg.get_by_role("button", name="Confirm update and archive").click()
        expect(pg.locator(".toast", has_text="past contributions archived")).to_be_visible()
        pg.goto(BASE + "/space/s6")
        expect(pg.locator(".vote-line")).to_contain_text("No ratings yet")
        expect(pg.get_by_role("tab", name="Experiences (0)")).to_be_visible()
        tab("Archived (1)")
        expect(pg.get_by_role("heading", name=re.compile("Before the update on"))).to_be_visible()
        pg.screenshot(path="/home/claude/r10_archived.png", full_page=True)
        step("approvals: criteria, edit vote, map + overlaps, notes, decline and move, flags; update -> archived")

        role("Paid account")
        nav("Points & membership")
        expect(pg.get_by_text("10 of 10 free model downloads")).to_be_visible()
        nav("Host a contest")
        expect(pg.locator(".steps")).to_have_count(0)                         # no judging step in the request
        pg.get_by_label("Which space?").fill("Jantar Mantar")
        expect(pg.locator(".space-pick")).to_have_count(1)
        expect(pg.locator(".map-small .pin")).to_have_count(1)
        pg.get_by_label("Which space?").fill("")
        pg.locator(".map-small .pin").first.click()
        expect(pg.locator(".space-picked")).to_be_visible()
        pg.locator(".space-pick").first.click()
        pg.get_by_text("Yes, it is privately owned").click()
        pg.get_by_label("Brief").fill("Brief")
        expect(pg.get_by_label("How many architects to shortlist")).to_have_value("5")    # suggested 5
        expect(pg.get_by_text("We suggest 5")).to_be_visible()
        pg.get_by_label("Total you will fund").fill("4,000")
        expect(pg.get_by_label("Payment to each shortlisted architect")).to_have_value("400")   # 10% suggestion
        expect(pg.locator(".budget-split")).to_contain_text("5 × $400 = $2,000")
        expect(pg.locator(".budget-split")).to_contain_text("$2,000")
        pg.get_by_label("Payment to each shortlisted architect").fill("900")
        pg.get_by_role("button", name="Send request").click()
        expect(pg.get_by_text("use up the whole budget")).to_be_visible()
        pg.get_by_label("Payment to each shortlisted architect").fill("300")
        expect(pg.locator(".input-prefix").first).to_have_text("$")
        pg.get_by_role("button", name="Send request").click()
        expect(pg.get_by_text("A private space needs its owner")).to_be_visible()
        expect(pg.locator(".demo-btn-inline .demo-btn-tag")).to_have_text("Demo")   # demo shortcut, styled apart
        pg.get_by_role("button", name=re.compile("Add sample file")).click()
        c0 = pg.evaluate("window.__confetti || 0")
        pg.get_by_role("button", name="Send request").click()
        expect(pg.get_by_role("heading", name="Request sent")).to_be_visible()
        assert pg.evaluate("window.__confetti || 0") == c0 + 1   # round 38: confetti
        expect(pg.get_by_text("$4,000, held in escrow")).to_be_visible()
        expect(pg.get_by_text("5 architects, paid $300 each")).to_be_visible()
        expect(pg.locator("dd", has_text="$2,500")).to_be_visible()                       # prize = 4,000 - 5 x 300
        pg.get_by_role("link", name="See hosted contests").click()
        hosted = pg.locator("#hosted")
        expect(hosted.get_by_text("Under team review")).to_be_visible()
        hosted.get_by_role("link", name="Ready to judge").click()
        # round 1: pick the shortlist
        expect(pg.get_by_role("heading", name=re.compile("^Pick the shortlist: Stepwell terrace"))).to_be_visible()
        pg.get_by_role("button", name=re.compile("Edge and rail")).click()
        expect(pg.get_by_role("heading", name="Edge and rail")).to_be_visible()
        expect(pg.get_by_role("link", name="Architect D (student)")).to_be_visible()      # collaborator name opens their page
        pg.get_by_label("Comment").fill("Strong idea; the rail doubles as lighting.")
        pg.get_by_text("Add to the shortlist").click()
        pg.get_by_role("button", name=re.compile("Lantern terrace")).click()
        pg.get_by_text("Add to the shortlist").click()
        pg.get_by_role("button", name=re.compile("Night steps")).click()
        expect(pg.get_by_text("The shortlist is full (2)")).to_be_visible()
        pg.get_by_role("button", name="Confirm shortlist (2)").click()
        pg.get_by_role("dialog").get_by_role("button", name="Confirm shortlist").click()
        expect(pg.get_by_role("heading", name="Round 2 is under way")).to_be_visible()
        pg.get_by_role("button", name=re.compile("Skip to the round 2 deadline")).click()
        # round 2: pick the winner from the shortlist only
        expect(pg.get_by_role("heading", name=re.compile("^Pick the winner"))).to_be_visible()
        expect(pg.locator(".judge-item")).to_have_count(2)
        pg.get_by_role("button", name=re.compile("Edge and rail")).click()
        pg.locator(".score-row").first.locator("input").nth(3).check()
        pg.get_by_text("Pick this proposal as the winner").click()
        pg.get_by_role("button", name="Announce winner").click()
        c0 = pg.evaluate("window.__confetti || 0")
        pg.get_by_role("dialog").get_by_role("button", name="Announce winner").click()
        expect(pg.get_by_role("heading", name="Winner announced: Edge and rail")).to_be_visible()
        assert pg.evaluate("window.__confetti || 0") == c0 + 1   # round 38: confetti
        pg.goto(BASE + "/contest/c2")
        expect(pg.get_by_role("heading", name="Winner")).to_be_visible()
        pg.goto(BASE + "/membership")
        expect(pg.get_by_role("columnheader", name=re.compile("^Paid"))).to_be_visible()
        expect(pg.get_by_role("row", name=re.compile("Share of the year-end surplus"))).to_be_visible()
        step("paid: counter, host request, judging, escrow")

        role("Private owner")
        open_space("Govind Devji Temple")
        pg.get_by_role("button", name="Options").click()
        expect(pg.get_by_role("button", name="Report an update")).to_be_visible()
        pg.get_by_role("link", name="Request removal of space on platform").click()
        pg.get_by_label("Your name").fill("Owner")
        pg.get_by_label("Email").fill("o@example.com")
        pg.get_by_role("button", name=re.compile("Add sample file")).last.click()
        pg.get_by_role("button", name="Send removal request").click()
        expect(pg.get_by_role("heading", name="Team review")).to_be_visible()
        pg.get_by_role("button", name="Team decides: remove").click()
        expect(pg.get_by_role("heading", name="Removed")).to_be_visible()
        role("Community member")
        nav("Contributions")
        expect(pg.get_by_role("heading", name=re.compile("Removed spaces"))).to_have_count(0)
        step("owner: Options -> removal -> review -> removed; no Removed section in Contributions")

        role("Architect")
        open_space("Isarlat")
        tab(re.compile("^Base Library"))
        expect(pg.get_by_role("heading", name="Processing…")).to_be_visible()
        expect(pg.locator(".captioned figcaption", has_text=re.compile("generated by AI from", re.I))).to_be_visible(timeout=8000)
        step("AI processing -> diagram")

        panel(True)
        pg.get_by_role("button", name="Reset demo data").click()
        panel(False)
        nav("Portfolio")
        expect(pg.get_by_role("heading", name="Published redesigns (3)")).to_be_visible()
        step("reset")

        # landing: section heading + See all link
        pg.goto(BASE + "/")
        expect(pg.get_by_role("heading", name="How a space gets better")).to_be_visible()
        pg.get_by_role("link", name="See all spaces").click()
        expect(pg.get_by_role("heading", name="Browse spaces")).to_be_visible()
        step("landing heading and See all link")

        # notes tool: N to start, N to add, note persists per page
        pg.goto(BASE + "/browse")
        pg.locator("h1").click()
        pg.keyboard.press("n")
        expect(pg.locator(".nt-toolbar")).to_be_visible()
        pg.keyboard.press("n")
        expect(pg.locator(".nt-toolbar")).to_contain_text("Click any text to attach a note")
        pg.get_by_role("heading", name="Browse spaces").click()
        pg.locator(".nt-popover textarea").fill("Make the filter row one line")
        pg.keyboard.press("Control+Enter")
        expect(pg.locator(".nt-marker")).to_have_count(1)
        expect(pg.locator(".nt-card")).to_contain_text("Make the filter row one line")
        expect(pg).to_have_url(BASE + "/browse")   # the click did not navigate
        pg.screenshot(path="/home/claude/r3_notes.png")
        nav("Contests")
        expect(pg.locator(".nt-marker")).to_have_count(0)
        expect(pg.locator(".nt-toolbar")).to_contain_text("Notes (1 on all pages)")
        nav("Browse spaces")
        expect(pg.locator(".nt-marker")).to_have_count(1)
        pg.reload()
        expect(pg.locator(".nt-marker")).to_have_count(1)    # survives reload
        pg.get_by_role("button", name="Delete note 1").click()
        expect(pg.locator(".nt-marker")).to_have_count(0)
        # Fill fields: sample answers in every empty field
        here = pg.url
        pg.goto(BASE + "/contact")
        pg.goto(here)
        pg.goto(BASE + "/space/s9/upload-redesign")
        pg.get_by_role("button", name="Fill fields").click()
        expect(pg.get_by_label("Title")).not_to_have_value("")
        expect(pg.get_by_label("Description")).not_to_have_value("")
        pg.get_by_role("button", name="Turn off").click()
        expect(pg.locator(".nt-toolbar")).to_have_count(0)
        step("notes: add, per-page, survives reload, delete, turn off")

        # sandbox: preview a variant in the app, then reset
        pg.goto(BASE.replace("#", "") + "sandbox.html")
        expect(pg.get_by_role("heading", name="Component sandbox")).to_be_visible()
        for gone in ["Compact row", "Votes lead", "Counts in a footer"]:            # round 44: removed
            expect(pg.locator("article.sb-variant h3", has_text=gone)).to_have_count(0)
        pg.locator("article", has_text="Type on the photo").get_by_role("button", name="Preview in the app").click()
        expect(pg.locator("article", has_text="Type on the photo").get_by_text("Showing in the app")).to_be_visible()
        pg.goto(BASE + "/browse")
        expect(pg.locator("main a.card-record")).to_have_count(0)
        pg.goto(BASE.replace("#", "") + "sandbox.html")
        pg.get_by_role("button", name="Back to defaults").click()
        pg.goto(BASE + "/browse")
        expect(pg.locator("a.card-record").first).to_be_visible()   # round 40: record card is the default
        step("sandbox preview applies in the app, reset restores default")

        # space page details from Sam's notes
        pg.goto(BASE + "/space/s1")
        expect(pg.locator(".space-head h1")).to_have_text("Jantar Mantar")
        expect(pg.get_by_text("Placeholder entry")).to_have_count(0)
        tab(re.compile("^Base Library"))
        expect(pg.locator(".captioned figcaption").first).to_contain_text(re.compile("generated by AI from", re.I))
        pg.get_by_role("tab", name=re.compile("^Experiences")).click()
        expect(pg.get_by_role("heading", name="What people say it’s like")).to_be_visible()
        expect(pg.get_by_text("Show all")).to_have_count(0)
        expect(pg.locator(".experience .exp-photos").first).to_be_visible()
        step("space page: hero, diagram credit in image, AI summary, photos on experiences")

        # dialog focus: moves in, Escape closes, returns to the button
        role("Community member")
        pg.goto(BASE + "/space/s1")
        btn = pg.locator(".space-head").get_by_role("button", name=re.compile("your experience"))
        btn.focus(); pg.keyboard.press("Enter")
        expect(pg.get_by_role("dialog")).to_be_visible()
        expect(pg.get_by_role("dialog").locator("button:not(.modal-x)").first).to_be_focused()   # skips the close X
        for _ in range(4): pg.keyboard.press("Tab")
        expect(pg.locator(".modal :focus")).to_have_count(1)     # focus stays in the dialog
        pg.keyboard.press("Escape")
        expect(pg.get_by_role("dialog")).to_have_count(0)
        expect(btn).to_be_focused()
        step("dialog focus trapped and restored")

        # browse search; map stays when nothing matches
        pg.goto(BASE + "/browse")
        pg.get_by_label("Search").fill("shade")
        expect(pg.get_by_text("14 spaces")).to_have_count(0)
        pg.get_by_label("Search").fill("qqqzz")
        expect(pg.get_by_text("No spaces match “qqqzz”")).to_be_visible()
        expect(pg.locator(".map")).to_be_visible()
        expect(pg.locator(".browse-empty").get_by_role("link", name="Create new interstitial space")).to_have_attribute("href", re.compile("name=qqqzz"))
        expect(pg.get_by_role("link", name="Create new interstitial space")).to_have_count(1)   # no header button
        pg.get_by_label("Search").fill("")
        expect(pg.locator("main a.card")).to_have_count(18)
        step("browse search; map kept on empty results")

        # map-first landing: search, add a place that isn't there
        role("Architect")
        view("Landing", "Map first")
        expect(pg.locator(".map-hero")).to_be_visible()
        pg.screenshot(path="/home/claude/r4_maplanding.png")
        # pins: click shows the card in the search panel, with its connected spaces
        pg.get_by_role("button", name=re.compile("^Gateway threshold, Jaipur Darwaza \\(east side\\), approved")).click()
        expect(pg.locator(".map-card", has_text="Gateway threshold, Jaipur Darwaza (east side)")).to_be_visible()   # round 40: card on the map
        expect(pg.get_by_label("Search for a space")).to_be_visible()              # search stays in the panel
        expect(pg.get_by_role("heading", name=re.compile(r"Connected spaces \([1-9]\)"))).to_be_visible()
        expect(pg.locator(".map-search .result-btn", has_text="Bench ledge inside the Jaipur Darwaza arch")).to_contain_text("Inside this space")
        expect(pg).to_have_url(BASE + "/")                                   # did not navigate
        pg.screenshot(path="/home/claude/r11_pin.png")
        pg.locator(".map-search .result-btn", has_text="Bench ledge").click()
        expect(pg.locator(".map-card", has_text="Bench ledge")).to_be_visible()
        expect(pg.locator(".map-search .result-btn", has_text="Gateway threshold")).to_contain_text("Contains this space")
        expect(pg.locator(".map-card")).not_to_contain_text("View record")         # round 44
        pg.locator(".map-card").click()
        expect(pg.locator(".space-head h1")).to_have_text("Bench ledge inside the Jaipur Darwaza arch")
        pg.go_back()
        # locate: new place (default demo setting)
        pg.get_by_role("button", name="Use my location").click()
        expect(pg.get_by_role("heading", name="Nothing documented here yet")).to_be_visible()
        expect(pg.locator(".pin-me")).to_be_visible()
        pg.screenshot(path="/home/claude/r5_locate_new.png")
        pg.locator(".map-search").get_by_role("button", name="Clear").click()
        # locate: existing space, switched in the Demo bar
        panel(True)
        pg.locator(".demo-control label", has_text="An existing space").click()
        panel(False)
        pg.get_by_role("button", name="Use my location").click()
        expect(pg.locator(".map-card", has_text="Stepwell terrace, Nahargarh foothill")).to_be_visible()
        expect(pg.get_by_text("You’re here")).to_be_visible()
        pg.get_by_role("button", name="Show all of Jaipur").click()
        pg.get_by_label("Search for a space").fill("stepwell")
        expect(pg.locator(".map-results li").first).to_contain_text("redesign")
        pg.get_by_label("Search for a space").fill("Hawa Mahal back steps")
        pg.get_by_role("button", name="Add this place").click()
        expect(pg.get_by_role("heading", name="Create new interstitial space")).to_be_visible()
        pg.get_by_role("button", name="Add photos").click()
        pg.get_by_role("button", name="Continue").click()
        for sel in pg.locator(".overlap-list select").all(): sel.select_option("overlap")   # version D (default)
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_label("Name of the space")).to_have_value("Hawa Mahal back steps")
        pg.goto(BASE + "/")
        expect(pg.get_by_role("heading", name="How a space gets better")).to_be_visible()
        step("map landing: search, add missing place with name prefilled")

        # demo drawer: notes counted per page and per view
        pg.goto(BASE + "/space/s2")
        pg.locator(".space-head h1").click()
        pg.keyboard.press("n"); pg.keyboard.press("n")
        pg.locator(".space-head h1").click()
        pg.locator(".nt-popover textarea").fill("Hero note")
        pg.keyboard.press("Control+Enter")
        panel(True)
        row = pg.locator(".demo-drawer li", has=pg.locator(".demo-page", has_text="Space page"))
        expect(row.locator(".demo-page").first.locator(".demo-notes")).to_have_text("1")
        expect(row.locator(".demo-view", has_text="portrait").locator(".demo-notes")).to_have_text("1")
        expect(row.locator(".demo-view", has_text="photo strip").locator(".demo-notes")).to_have_count(0)
        pg.screenshot(path="/home/claude/r4_drawer.png")
        pg.locator(".demo-drawer .demo-page", has_text="Waiting for review").click()
        expect(pg.get_by_role("heading", name="Waiting for review")).to_be_visible()   # switched role to moderator
        panel(False)
        pg.get_by_role("button", name="Turn off").click()
        step("demo drawer: notes per page and view; opening a page switches role")

        # discussions: second kind with its own colour, copy and clear
        pg.on("dialog", lambda d: d.accept())
        pg.goto(BASE + "/browse")
        pg.locator("h1").click()
        pg.keyboard.press("d")
        pg.keyboard.press("d")
        expect(pg.locator(".nt-toolbar")).to_contain_text("Click any text to attach a discussion")
        pg.get_by_role("heading", name="Browse spaces").click()
        expect(pg.locator(".nt-popover.nt-kind-discussion")).to_be_visible()
        pg.locator(".nt-popover textarea").fill("Do we want search here at all?")
        pg.keyboard.press("Control+Enter")
        pg.keyboard.press("n")
        pg.locator("main p.small.muted").first.click()
        pg.locator(".nt-popover textarea").fill("Count reads oddly")
        pg.keyboard.press("Control+Enter")
        expect(pg.locator(".nt-marker.nt-kind-discussion")).to_have_count(1)
        expect(pg.locator(".nt-marker.nt-kind-note")).to_have_count(1)
        expect(pg.get_by_role("button", name="Copy discussions")).to_be_visible()
        expect(pg.get_by_role("button", name="Clear notes")).to_be_visible()
        pg.screenshot(path="/home/claude/r5_discuss.png")
        panel(True)
        row = pg.locator(".demo-drawer li", has=pg.locator(".demo-page", has_text="Browse spaces"))
        expect(row.locator(".demo-notes.demo-discuss")).to_have_text("0/1")
        panel(False)
        pg.get_by_role("button", name="Clear discussions").click()
        pg.locator(".nt-menu-item", has_text="This page").click()
        expect(pg.locator(".nt-marker.nt-kind-discussion")).to_have_count(0)
        expect(pg.locator(".nt-marker.nt-kind-note")).to_have_count(1)
        pg.get_by_role("button", name="Clear notes").click()
        pg.locator(".nt-menu-item", has_text="This page").click()
        pg.get_by_role("button", name="Turn off").click()
        step("discussions: own colour, numbering, copy and clear; Demo bar counts both")

        # browse: address or lat, lon search
        pg.goto(BASE + "/browse")
        expect(pg.get_by_placeholder("Enter address or lat, lon")).to_be_visible()
        pg.get_by_label("Search").fill("26.9239, 75.8267")
        expect(pg.get_by_text("within 500 m of 26.9239, 75.8267, nearest first")).to_be_visible()
        expect(pg.locator("main a.card").first).to_contain_text("Badi Chaupar")
        expect(pg.locator(".pin-me")).to_be_visible()
        pg.get_by_label("Search").fill("Govind Dev")
        expect(pg.locator("main a.card", has_text="Govind Devji Temple")).to_be_visible()
        step("browse: address or lat, lon search")

        # contest page: entries with dates, no dividers, full prize copy
        pg.goto(BASE + "/contest/c1")
        expect(pg.get_by_text(re.compile("^[23] concepts"))).to_be_visible()
        expect(pg.locator(".entries li")).to_have_count(0)                 # who entered stays private
        expect(pg.locator("aside")).to_contain_text("Round 1 deadline")
        expect(pg.locator("aside")).to_contain_text("Round 2 deadline")
        expect(pg.locator("aside")).to_contain_text("to each of the 5 shortlisted architects")
        expect(pg.get_by_role("heading", name="Who is paid")).to_be_visible()
        expect(pg.locator(".rounds li")).to_have_count(4)
        expect(pg.get_by_text("The winner receives the full prize.")).to_have_count(0)
        expect(pg.get_by_text("hosting share")).to_have_count(0)
        # round 35: every contest is open to any architect, licensed or student
        role("Architect")
        pg.goto(BASE + "/contest/c3")
        expect(pg.locator("aside")).to_contain_text("Any architect on reSPACE")
        expect(pg.get_by_role("link", name="Submit an entry")).to_be_visible()
        expect(pg.locator(".demo-drawer .demo-view", has_text="Students only")).to_have_count(0)
        pg.goto(BASE + "/contest/c3/enter")
        expect(pg.get_by_role("heading", name="You can’t enter this contest")).to_have_count(0)
        step("contest: entry count only, full prize; open to any architect")

        # create space: photos without location can't continue; version B overlay with "same space"
        role("Community member")
        panel(True)
        pg.locator(".demo-control", has_text="Photos have location data").locator("label", has_text="No").click()
        panel(False)
        pg.goto(BASE + "/space/new")
        pg.get_by_role("button", name="Add photos").click()
        expect(pg.get_by_text("These photos have no location data").first).to_be_visible()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_text("Step 1 of 4:")).to_be_visible()                      # did not move on
        panel(True)
        pg.locator(".demo-control", has_text="Photos have location data").locator("label", has_text="Yes").click()
        panel(False)
        view("Create new space", "B: Upload photos first")
        dlg = pg.get_by_role("dialog", name="Upload photos of the space")
        expect(dlg).to_be_visible()
        dlg.get_by_role("button", name="Add photos").click()
        dlg.get_by_role("button", name="Add photos").click()
        pg.screenshot(path="/home/claude/r7_overlay.png")
        dlg.get_by_role("button", name="Continue").click()
        expect(pg.locator("aside .photo-tile")).to_have_count(2)
        expect(pg.get_by_text("Step 1 of 4:")).to_be_visible()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_text("Step 2 of 4:")).to_be_visible()
        pg.locator(".relation", has_text="Chai stall steps").locator(".chip", has_text="Same space").click()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_text("so the questionnaire is skipped")).to_be_visible()
        pg.get_by_label("What is it like?").fill("Morning tea crowd, always.")
        pg.get_by_role("button", name="Review").click()
        pg.get_by_role("button", name="Add to this space").click()
        expect(pg.locator(".banner .notice-title", has_text="Experience added")).to_be_visible()
        expect(pg.locator(".space-head h1")).to_have_text("Chai stall steps outside Jaipur Darwaza")
        # version C: confirmation overlay after the map
        view("Create new space", "C: Confirm nearby")
        pg.get_by_role("button", name="Add photos").click()
        pg.get_by_role("button", name="Continue").click()
        pg.get_by_role("button", name="Continue").click()
        dlg = pg.get_by_role("dialog", name="Is it one of these nearby spaces?")
        expect(dlg).to_be_visible()
        pg.screenshot(path="/home/claude/r8_confirm.png")
        dlg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_label("Name of the space")).to_be_visible()
        expect(pg.get_by_role("heading", name="Is it one of these nearby spaces?")).to_have_count(0)
        view("Create new space", "A: Nearby spaces")
        step("create space: location required; version B overlay merges into an existing space")

        # contests: sections, closed contest with winner and plans, on the space page too
        pg.goto(BASE + "/contests")
        for h in ["Open now", "With the co-host", "Closed"]:
            expect(pg.get_by_role("heading", name=re.compile(f"^{h} \\(\\d\\)"))).to_be_visible()
        pg.locator("a.card", has_text="A place to wait at Jaipur Darwaza").click()
        expect(pg.get_by_role("heading", name="Winner")).to_be_visible()
        expect(pg.get_by_role("heading", name="What happens next")).to_be_visible()
        expect(pg.locator(".plans li")).to_have_count(4)
        pg.screenshot(path="/home/claude/r7_contest_closed.png", full_page=True)
        # round 40: no contest running on s4, so no Contests tab; Options offers to host one
        pg.goto(BASE + "/space/s4?tab=contests")
        expect(pg.get_by_role("tab", name=re.compile("^Contests"))).to_have_count(0)
        expect(pg.get_by_role("tab", name=re.compile("^Experiences"))).to_have_attribute("aria-selected", "true")
        pg.locator(".space-head").get_by_role("button", name="Options").click()
        pg.get_by_role("link", name="Request to host a contest").click()
        expect(pg).to_have_url(re.compile(r"#/contest/request\?space=s4$"))
        step("contests grouped; closed shows winner and plans on the contest page; space without a running contest offers to host one")

        # demo bar: space variations
        panel(True)
        pg.locator(".demo-chip", has_text="Judging contest").click()
        panel(False)
        expect(pg).to_have_url(BASE + "/space/s5")
        panel(True)
        pg.locator(".demo-chip", has_text="Has connected spaces").click()
        panel(False)
        expect(pg).to_have_url(BASE + "/space/s4")
        pg.goto(BASE + "/terms")
        expect(pg.get_by_role("heading", name="Terms of Use", exact=True)).to_be_visible()
        step("demo bar space variations; terms heading")

        # notes menus: copy and clear per kind, this page or all pages
        pg.goto(BASE + "/browse")
        pg.locator("h1").click()
        pg.keyboard.press("n"); pg.keyboard.press("n")
        pg.get_by_role("heading", name="Browse spaces").click()
        pg.locator(".nt-popover textarea").fill("A")
        pg.keyboard.press("Control+Enter")
        pg.keyboard.press("d")
        pg.get_by_role("heading", name="Browse spaces").click()
        pg.locator(".nt-popover textarea").fill("B")
        pg.keyboard.press("Control+Enter")
        nav("Contests")
        pg.keyboard.press("n")
        pg.locator("h1").click()
        pg.locator(".nt-popover textarea").fill("C")
        pg.keyboard.press("Control+Enter")
        pg.get_by_role("button", name="Clear notes").click()
        pg.screenshot(path="/home/claude/r8_notes_menu.png")
        pg.locator(".nt-menu-item", has_text="All pages").click()
        expect(pg.locator(".nt-marker")).to_have_count(0)
        nav("Browse spaces")
        expect(pg.locator(".nt-marker.nt-kind-note")).to_have_count(0)
        expect(pg.locator(".nt-marker.nt-kind-discussion")).to_have_count(1)
        pg.get_by_role("button", name="Clear everything").click()
        expect(pg.locator(".nt-marker")).to_have_count(0)
        pg.get_by_role("button", name="Turn off").click()
        step("notes: clear notes on all pages keeps discussions; clear everything")

        # discussions: respond, tally discussed/total, nested counts add up
        pg.goto(BASE + "/space/s2")
        view("Space page", "portrait")
        pg.locator(".space-head h1").click()
        pg.keyboard.press("d"); pg.keyboard.press("d")
        pg.locator(".space-head h1").click()
        pg.locator(".nt-popover textarea").fill("Is the hero too tall?")
        pg.keyboard.press("Control+Enter")
        pg.keyboard.press("d")
        pg.locator(".synthesis h3").click()
        pg.locator(".nt-popover textarea").fill("Rename this section?")
        pg.keyboard.press("Control+Enter")
        pg.keyboard.press("n")
        pg.locator(".synthesis h3").click()
        pg.locator(".nt-popover textarea").fill("Note on s2")
        pg.keyboard.press("Control+Enter")
        expect(pg.locator(".nt-group.nt-kind-discussion .nt-count")).to_have_text("0/2")
        pg.get_by_role("button", name="Respond to discussion 1").click()
        pg.get_by_label("Response to discussion 1").fill("Yes, cut it to 60%.")
        pg.keyboard.press("Control+Enter")
        expect(pg.locator(".nt-reply")).to_contain_text("Yes, cut it to 60%.")
        expect(pg.locator(".nt-group.nt-kind-discussion .nt-count")).to_have_text("1/2")
        expect(pg.locator(".nt-marker.nt-discussed")).to_have_count(1)
        pg.screenshot(path="/home/claude/r9_reply.png")
        # one more discussion on another space, in the photo strip header
        view("Space page", "photo strip")
        pg.goto(BASE + "/space/s4")
        pg.keyboard.press("d")
        pg.locator(".space-head h1").click()
        pg.locator(".nt-popover textarea").fill("Tabs: related spaces placement")
        pg.keyboard.press("Control+Enter")
        panel(True)
        row = pg.locator(".demo-drawer li", has=pg.locator(".demo-page", has_text="Space page"))
        expect(row.locator(".demo-page").first.locator(".demo-discuss")).to_have_text("1/3")
        expect(row.locator(".demo-page").first.locator(".demo-notes:not(.demo-discuss)")).to_have_text("1")
        expect(row.locator(".demo-view", has_text="portrait").locator(".demo-discuss")).to_have_text("1/2")
        expect(row.locator(".demo-view", has_text="photo strip").locator(".demo-discuss")).to_have_text("0/1")
        expect(row.locator(".demo-chip", has_text="Approved").locator(".demo-discuss")).to_have_text("1/2")
        expect(row.locator(".demo-chip", has_text="Closed contest").locator(".demo-discuss")).to_have_text("0/1")
        expect(row.locator(".demo-chip", has_text="Pending").locator(".demo-notes")).to_have_count(0)
        pg.screenshot(path="/home/claude/r9_drawer.png")
        panel(False)
        # responses survive reload and are copied with the discussion
        pg.context.grant_permissions(["clipboard-read", "clipboard-write"])
        pg.get_by_role("button", name="Copy discussions").click()
        pg.locator(".nt-menu-item", has_text="All pages").click()
        clip = pg.evaluate("navigator.clipboard.readText()")
        assert "↳ Yes, cut it to 60%." in clip and "(1/2 discussed)" in clip, clip
        expect(pg.locator(".demo-pill .demo-discuss")).to_have_text("1/3")
        pg.get_by_role("button", name="Clear everything").click()
        pg.get_by_role("button", name="Turn off").click()
        view("Space page", "portrait")
        step("discussions: respond, 1/3 discussed tally, nested counts by view and by space")

        # contest entry: round 1 concept form; paid members enter free
        role("Architect")
        pg.goto(BASE + "/contest/c3")
        pg.get_by_role("link", name="Submit an entry").first.click()
        expect(pg).to_have_url(BASE + "/contest/c3/enter")
        expect(pg.locator(".crumbs, nav[aria-label='Breadcrumb']").first).to_contain_text("Contests")
        pg.get_by_label("Statement").fill("word " * 301)
        expect(pg.get_by_text("301 of 300 words")).to_be_visible()
        pg.get_by_label("Title").fill("Too long")
        walk_action("concept sheet", close=True)
        pg.get_by_role("checkbox", name="I have read and agree to these terms").check()
        pg.get_by_role("button", name="Pay $25 and submit").click()
        expect(pg.get_by_text("Keep the statement to 300 words")).to_be_visible()
        pg.screenshot(path="/home/claude/r17_concept.png", full_page=True)
        pg.goto(BASE + "/contest/c1/enter")
        expect(pg.get_by_role("heading", name=re.compile("^(Submit a concept|You’ve already entered this contest)$"))).to_be_visible()
        role("Paid account")
        pg.goto(BASE + "/contest/c3/enter")
        expect(pg.get_by_role("heading", name="Architects only")).to_be_visible()
        step("round 1 concept form: word limit, entry fee; one entry per contest")

        # space ranking, footer, nav
        pg.goto(BASE + "/")
        hdr = pg.locator(".header")
        expect(hdr.get_by_role("link", name="Terms")).to_have_count(0)
        hdr.get_by_role("link", name="Space ranking").click()
        rows = pg.locator("table tbody tr")
        expect(rows.first).to_contain_text("Badi Chaupar")   # 57 votes
        pg.locator(".segment", has_text="Latest added").click()
        first_latest = rows.first.inner_text()
        assert "Badi Chaupar" not in first_latest, first_latest
        pg.get_by_label("Country").select_option("India")
        pg.get_by_label("City").select_option("Jaipur")
        expect(pg.get_by_text("in Jaipur.")).to_be_visible()
        pg.screenshot(path="/home/claude/r9_space_ranking.png", full_page=True)
        foot = pg.locator("footer.footer")
        for name in ["Terms of Use", "Privacy policy", "About us", "Contact us"]:
            expect(foot.get_by_role("link", name=name)).to_be_visible()
        foot.get_by_role("link", name="About us").click()
        expect(pg.get_by_role("heading", name="About us")).to_be_visible()
        pg.screenshot(path="/home/claude/r9_footer.png", full_page=True)
        step("space ranking sort and filters; footer links; Terms out of the header")

        # round 10: visitor intro, About us, browse location filter
        pg.remove_locator_handler(pg.get_by_role("dialog", name="What is an interstitial space?"))
        role("Visitor")
        pg.goto(BASE + "/browse"); pg.goto(BASE + "/")
        intro = pg.get_by_role("dialog", name="What is an interstitial space?")
        expect(intro).to_be_visible()
        expect(intro.locator(".modal-head").get_by_role("button", name="Close")).to_be_visible()   # round 14: X in the title row
        expect(intro.get_by_role("heading", name="How is it different from a third space?")).to_be_visible()   # round 44
        expect(intro.get_by_text("This map shows every space")).to_have_count(0)
        pg.screenshot(path="/home/claude/r10_intro.png")
        intro.get_by_role("link", name="Learn more about us").click()
        expect(pg.get_by_role("heading", name="About us", exact=True)).to_be_visible()
        for h in ["What is an interstitial space?", "What we’re trying to do", "Who it’s for"]:
            expect(pg.get_by_role("heading", name=h)).to_be_visible()
        pg.screenshot(path="/home/claude/r10_about.png", full_page=True)
        pg.goto(BASE + "/")
        expect(pg.get_by_role("dialog")).to_have_count(0)          # once per visit
        expect(pg.locator(".map-hero")).to_be_visible()
        pg.add_locator_handler(pg.get_by_role("dialog", name="What is an interstitial space?"),
                               lambda d: d.get_by_role("button", name="Explore the map").click())
        nav("Browse spaces")
        expect(pg.get_by_label("Country")).to_be_visible()
        pg.get_by_label("Country").select_option("India")
        pg.get_by_label("City").select_option("Jaipur")
        chips = pg.locator(".type-chips label.chip")                          # round 40: type chips with counts
        expect(chips.first).to_have_text(re.compile(r"^All \(\d+\)$"))
        expect(chips).to_have_count(6)        # only types found in Jaipur
        step("visitor intro overlay once, About us, browse location filter with matching types")

        # round 10: architect approvals chip, profile links, report an update, create-space points and Other type
        role("Moderator")                                                     # round 42: 10 reviews a year
        chip = pg.locator(".approvals-chip")
        expect(chip).to_contain_text("6/10")
        assert "a year" in chip.get_attribute("title")
        chip.click()
        expect(pg.get_by_role("heading", name="Waiting for review")).to_be_visible()
        expect(pg.get_by_text("6 of 10 reviews this year")).to_be_visible()
        role("Architect")                                                     # round 42: 38 points, below moderator level
        expect(pg.locator(".approvals-chip")).to_have_count(0)               # round 47: progress moved into the account menu
        pg.get_by_role("button", name=re.compile("^Architect A")).click()
        prog = pg.locator(".menu-progress")
        expect(prog).to_contain_text("38 of 50 points")
        prog.click()
        expect(pg.get_by_role("heading", name="Moderators approve new spaces")).to_be_visible()
        expect(pg.get_by_text("38 of 50 points to moderator level")).to_be_visible()
        expect(pg.locator("table")).to_have_count(0)
        pg.goto(BASE + "/moderation/s9")
        expect(pg.get_by_role("heading", name="Moderators approve new spaces")).to_be_visible()
        pg.goto(BASE + "/space/s9")
        expect(pg.locator(".pending-note").get_by_role("button", name="Moderate")).to_have_count(0)
        expect(pg.locator(".pending-note")).to_contain_text("moderators are checking")
        nav("Profile")
        pg.get_by_label("LinkedIn").fill("linkedin.com/in/arch-a")
        pg.get_by_label("City").fill("Jaipur")
        pg.get_by_role("button", name="Save changes").click()
        pg.goto(BASE + "/architect/u-a1")
        expect(pg.locator(".profile-links").get_by_role("link", name=re.compile("LinkedIn"))).to_have_attribute("href", "https://linkedin.com/in/arch-a")
        role("Community member")
        pg.goto(BASE + "/space/s3")
        pg.get_by_role("button", name="Options").click()
        pg.get_by_role("button", name="Report an update").click()
        dlg = pg.get_by_role("dialog", name="Report an update")
        dlg.get_by_role("button", name="Submit update").click()
        expect(dlg.get_by_text("Describe what changed")).to_be_visible()
        expect(dlg.get_by_text("Add at least one photo")).to_be_visible()
        dlg.get_by_label("What changed?").fill("The steps were rebuilt in stone with a handrail.")
        dlg.get_by_role("button", name="Take a photo").click()
        dlg.get_by_role("button", name="Submit update").click()
        done = pg.get_by_role("dialog", name="Update received")
        expect(done).to_contain_text("sent to the moderators to approve")
        done.get_by_role("button", name="Done").click()
        expect(pg.get_by_text("An update was reported on")).to_be_visible()
        pg.goto(BASE + "/space/new")
        pg.get_by_role("button", name="Take a photo").click()
        pg.get_by_role("button", name="Continue").click()
        pg.get_by_role("button", name="Continue").click()
        if pg.get_by_role("dialog").count(): pg.get_by_role("dialog").get_by_role("button", name="Continue").click()
        expect(pg.locator(".points-meter")).to_contain_text("0 of 5 details")
        pg.get_by_role("button", name="Choose materials").click()
        pg.locator(".multi-option", has_text="Sandstone").click()
        pg.get_by_role("button", name="Done").click()
        pg.get_by_label("Senses: sound, smell, light, temperature").fill("Loud")
        expect(pg.locator(".points-meter")).to_contain_text("2 of 5 details: +0.5 points")
        expect(pg.get_by_label("3D scans")).to_have_count(0)
        expect(pg.get_by_label("Photos of the surroundings")).to_have_count(0)
        pg.get_by_label("Type").select_option("other")
        expect(pg.get_by_label("Name the new type")).to_be_visible()
        pg.screenshot(path="/home/claude/r10_questionnaire.png", full_page=True)
        step("approvals chip 3/10, profile links on public page, report an update, points per detail, Other type")

        # round 11: space header, Moderate popup, time ago, designer, 3D model upload, contributions icons
        role("Architect")
        pg.goto(BASE + "/space/s3")
        expect(pg.locator(".space-head")).to_contain_text("Designed by Architect C")
        expect(pg.get_by_role("button", name="Options").locator(".caret")).to_have_count(1)
        h1 = pg.locator(".space-head h1").bounding_box()
        vote = pg.locator(".space-head .vote-line").bounding_box()
        assert vote["y"] > h1["y"] + h1["height"], "votes sit under the heading"
        pg.get_by_role("button", name="Options").click()
        pg.get_by_role("button", name="Designate designer").click()
        dd = pg.get_by_role("dialog", name="Designate designer")
        dd.get_by_label("Architect").select_option(label="Architect A (you)")
        dd.get_by_role("button", name="Send for confirmation").click()
        pg.get_by_role("dialog", name="Designer sent for confirmation").get_by_role("button", name="Done").click()
        expect(pg.locator(".experience time").first).to_have_text(re.compile(r"(ago|today|yesterday)"))
        role("Moderator")
        pg.goto(BASE + "/space/s9")                                   # pending, created by someone else
        expect(pg.locator(".space-head .pending-note")).to_be_visible()
        pn = pg.locator(".pending-note").bounding_box()
        assert pn["y"] < pg.locator(".space-head .vote-line").bounding_box()["y"], "pending note above votes"
        pg.locator(".pending-note").get_by_role("button", name="Moderate").click()
        expect(pg).to_have_url(re.compile("#/moderation/s9$"))                # Moderate opens the review page
        expect(pg.get_by_role("link", name="View public page")).to_be_visible()
        md = pg.locator("aside")
        expect(md.get_by_text("Is it right for reSPACE?")).to_be_visible()
        expect(md.get_by_label("Alternative: it’s part of an existing space")).to_be_visible()
        pg.screenshot(path="/home/claude/r11_moderate.png")
        md.get_by_label("Reason (public)").fill("It is a shop plinth used privately, not a public space.")
        md.get_by_role("button", name="Submit vote: decline").click()
        expect(pg.get_by_role("dialog")).to_have_count(0)
        role("Moderator")
        nav("Waiting for review")
        expect(pg.get_by_role("heading", name=re.compile("^Designer credits"))).to_have_count(0)   # round 32: in the main list
        claim = pg.locator("tr", has_text="Designer credit").filter(has_text="Badi Chaupar")
        claim.get_by_role("button", name="Confirm").click()
        pg.goto(BASE + "/space/s3")
        expect(pg.locator(".space-head")).to_contain_text("Designed by Architect A")
        role("Community member")
        nav("Contributions")
        expect(pg.locator("thead")).to_contain_text("Latest contribution")
        expect(pg.locator(".status-icon.status-approved").first).to_contain_text("Approved")
        expect(pg.locator(".status-icon.status-pending").first).to_contain_text("Pending")
        pg.screenshot(path="/home/claude/r11_contributions.png", full_page=True)
        step("space header order + caret, Moderate popup, designer claim -> moderator confirms, time ago, 3D upload, contribution icons")

        # round 12: landing "new space here" + lat,lon search
        role("Community member")
        pg.goto(BASE + "/")
        expect(pg.get_by_label("Search for a space")).to_have_attribute("placeholder", "Search location or lat, lon")
        panel(True)
        pg.locator(".demo-control", has_text="finds").locator("label", has_text="An existing space").click()
        panel(False)
        pg.get_by_role("button", name="Use my location").click()
        expect(pg.get_by_text("You’re here: this space is")).to_be_visible()
        pg.get_by_role("button", name="Document a new space here").click()
        expect(pg.get_by_role("heading", name="Create new interstitial space")).to_be_visible()
        pg.goto(BASE + "/")
        pg.get_by_label("Search for a space").fill("26.9196, 75.8309")
        expect(pg.locator(".map-results")).to_contain_text("within 500 m of 26.9196, 75.8309")
        step("landing: new space even when one is found; lat, lon search")

        # round 12: create space version D, answering on the map
        view("Create new space", "D: Choose on the map")
        pg.get_by_role("button", name="Take a photo").click()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_text("Step 2 of 4:")).to_be_visible()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.locator(".error", has_text="Say how your space relates to")).to_be_visible()   # gated
        rows = pg.locator(".overlap-list li")
        n = rows.count()
        assert n >= 2, n
        area = lambda: int(re.search(r"About (\d+) m²", pg.locator(".area-map + p").inner_text()).group(1))
        a0 = area()
        # "It is inside my new space" grows the area to cover it (via the dot's popover)
        small = pg.locator(".overlap-list li", has_text="Bench ledge").first
        pg.locator(".pin-anchor .pin[aria-label*='Bench ledge']").click()
        pop = pg.locator(".map-popover")
        expect(pop).to_contain_text("Bench ledge")
        pg.screenshot(path="/home/claude/r12_popover.png")
        pop.get_by_label("How does it relate to your space?").select_option("child")
        expect(pop).to_have_count(0)
        assert area() > a0, (a0, area())
        # answer the rest from the list (same choices as the popovers)
        for i in range(pg.locator(".overlap-list li").count()):
            sel = pg.locator(".overlap-list li").nth(i).locator("select")
            if not sel.input_value(): sel.select_option("overlap")
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_label("Name of the space")).to_be_visible()
        expect(pg.get_by_role("heading", name="Is it one of these nearby spaces?")).to_have_count(0)
        # "Same space": confirm, then add an experience to that space with the photos carried over
        pg.get_by_role("button", name="Back").click()
        pg.locator(".overlap-list li", has_text="Gateway threshold, Jaipur Darwaza (east side)").locator("select").select_option("same")
        same = pg.get_by_role("dialog", name=re.compile("Add your experience to Gateway threshold"))
        same.get_by_role("button", name="Cancel").click()
        expect(pg.get_by_role("dialog")).to_have_count(0)
        pg.locator(".overlap-list li", has_text="Gateway threshold, Jaipur Darwaza (east side)").locator("select").select_option("same")
        pg.get_by_role("button", name="Add my experience there").click()
        expect(pg.locator(".space-head h1")).to_have_text("Gateway threshold, Jaipur Darwaza (east side)")
        wiz = pg.get_by_role("dialog", name=re.compile("your experience"))
        expect(wiz.get_by_text("carried over from creating a space")).to_be_visible()
        pg.keyboard.press("Escape"); expect(wiz).to_have_count(0)
        view("Create new space", "A: Nearby spaces")
        step("create space D: popover answers gate Continue, child grows the area, same space -> experience there")

        # round 12: header line, designer not on the platform, collaborators
        role("Architect")
        pg.goto(BASE + "/space/s1")
        acts = pg.locator(".space-head-actions")
        boxes = [acts.locator(sel).bounding_box() for sel in (".btn-primary", "button:has-text('Options')")]
        assert max(b["y"] for b in boxes) - min(b["y"] for b in boxes) < 12, boxes   # one line
        assert pg.locator(".space-head .vote-line").bounding_box()["y"] > boxes[0]["y"], "votes sit below the actions (round 40)"
        pg.get_by_role("button", name="Options").click()
        pg.get_by_role("button", name="Designate designer").click()
        dd = pg.get_by_role("dialog", name="Designate designer")
        dd.get_by_label("Architect").select_option("outside")
        dd.get_by_role("button", name="Send for confirmation").click()
        expect(dd.get_by_text("Enter their name or studio.")).to_be_visible()
        dd.get_by_label("Their name or studio").fill("Studio Sangath")
        dd.get_by_role("button", name="Send for confirmation").click()
        pg.get_by_role("dialog").get_by_role("button", name="Done").click()
        pg.goto(BASE + "/space/s5?tab=redesigns")
        pg.locator(".tabpanel").get_by_role("link", name="Upload redesign").click()
        pg.get_by_role("button", name="Add collaborator").click()
        cd = pg.get_by_role("dialog", name="Invite collaborators")
        cd.get_by_label("Find people by name, or enter an email").fill("Architect B")
        cd.get_by_role("button", name="Add Architect B").click()
        cd.get_by_label("Find people by name, or enter an email").fill("mira@studio.example")
        cd.get_by_role("button", name="Invite").click()
        pg.screenshot(path="/home/claude/r12_collab.png")
        cd.get_by_role("button", name="Done").click()
        expect(pg.locator(".collab")).to_have_count(2)
        pg.get_by_label("Title").fill("Shared chowk shade")
        pg.get_by_label("Description").fill("A light canopy over the chowk steps, shared by stalls.")
        pg.get_by_role("button", name=re.compile("Add sample file")).last.click()
        pg.get_by_role("button", name="Continue").click()
        pg.locator(".chip", has_text="Metric").click()
        pg.get_by_role("checkbox", name="I have read and agree to these terms").check()
        pg.get_by_role("button", name="Continue").click()
        pg.get_by_role("button", name="Publish").click()
        pg.locator("a.card", has_text="Shared chowk shade").click()
        expect(pg.locator("main")).to_contain_text("with Architect B, mira@studio.example")
        role("Architect")
        pg.goto(BASE + "/contest/c3/enter")
        expect(pg.get_by_role("button", name="Add collaborator")).to_be_visible()
        role("Moderator")
        nav("Waiting for review")
        expect(pg.locator("tr", has_text="Studio Sangath")).to_contain_text("not on the platform")
        step("header on one line; designer not on the platform; collaborators on redesign and entry")

        # round 13: ghost points, create space D default, buy diagrams, populated space, toast, terms
        view("Create new space", "D: Choose on the map")
        role("Architect")
        pg.goto(BASE + "/points")
        expect(pg.get_by_text("Your points", exact=True)).to_be_visible()
        expect(pg.get_by_text("Ghost dollars: unrealized surplus share")).to_be_visible()
        expect(pg.locator("main")).to_contain_text("Only paid members get a share of the year-end surplus.")
        expect(pg.locator("main")).to_contain_text("won’t count toward a surplus share if you upgrade later")
        expect(pg.locator("header .badge-dashed")).to_have_count(0)                  # points are real for everyone
        pg.goto(BASE + "/architect/u-a2")
        expect(pg.locator("main header")).not_to_contain_text("pts")
        pg.goto(BASE + "/earnings")
        expect(pg.get_by_text("Ghost dollars: unrealized surplus share")).to_be_visible()
        expect(pg.locator(".grid .card").first).to_contain_text("download")
        expect(pg.get_by_role("link", name="Compare free and paid")).to_have_count(0)
        pg.locator(".payout-box .tip").hover()
        expect(pg.get_by_role("tooltip")).to_contain_text("Only paid members are paid out")
        pg.goto(BASE + "/space/new")
        expect(pg.locator(".note", has_text="3D scans")).to_be_visible()
        pg.get_by_role("button", name="Take a photo").click()
        pg.get_by_role("button", name="Continue").click()
        rows = pg.locator(".overlap-list li")
        n = rows.count()
        assert n >= 1, "D lists overlapping spaces"
        expect(rows.first.locator(".mark-num")).to_have_text("1")
        expect(pg.locator(".pin-num", has_text=re.compile("^1$"))).to_have_count(1)
        opts = rows.first.locator("select option").all_inner_texts()
        assert "Not related" not in opts and "They share part of the area" in opts, opts
        for i in range(n): rows.nth(i).locator("select").select_option("overlap")
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_role("heading", name="More details")).to_have_count(0)
        pg.get_by_label("Name of the space").fill("Round 13 steps")
        pg.get_by_label("How did it feel to be there?").fill("Calm")
        pg.get_by_role("button", name="Choose materials").click()
        pg.get_by_label("Filter materials").fill("brick")
        expect(pg.locator(".multi-option")).to_have_count(2)
        pg.locator(".multi-option", has_text="Fired brick").click()
        pg.get_by_role("button", name="Done").click()
        expect(pg.locator(".collab", has_text="Fired brick")).to_be_visible()
        pg.get_by_role("button", name="Review").click()
        pg.get_by_role("button", name="Submit space").click()
        expect(pg.locator(".points-fx")).to_contain_text("pending")
        pg.get_by_role("tab", name=re.compile("Connected spaces")).click()
        expect(pg.locator("main")).to_contain_text("Shares part of its area with")
        x = pg.locator(".toast-x").first
        assert x.evaluate("e => getComputedStyle(e).color") != x.evaluate("e => getComputedStyle(e).backgroundColor")
        assert x.evaluate("e => getComputedStyle(e).backgroundColor") != "rgba(0, 0, 0, 0)", "Dismiss has a solid chip"
        pg.goto(BASE + "/space/s2")
        tabs = pg.get_by_role("tablist").text_content()   # round 46: tabs are capitalised by CSS
        for t in ["Experiences (", "Base Library (2)", "Redesigns (2)", "Connected spaces (1)", "Contests (1)", "Archived (1)"]:
            assert t in tabs, (t, tabs)
        assert "Spatial diagrams" not in tabs and "3D model" not in tabs, tabs   # round 32: one Base Library tab
        expect(pg.get_by_role("link", name="Buy this diagram")).to_have_count(0)
        pg.goto(BASE + "/terms")
        expect(pg.get_by_role("heading", name="Points, payouts and the surplus")).to_be_visible()
        pg.goto(BASE + "/points")
        pg.locator("main").get_by_role("button", name="Upgrade", exact=True).click()
        pg.get_by_role("button", name="Start paid tier").click()
        expect(pg.get_by_text("Your points", exact=True)).to_be_visible()
        expect(pg.locator("main")).to_contain_text("Points from today count toward your surplus share")
        pg.screenshot(path="/home/claude/r13_points_paid.png", full_page=True)
        step("ghost points, paid payouts; create space D numbered pins, no Not related, materials picker, points animation; buy diagram; populated s2; toast; terms")

        # round 14: intro close X, login remember me + tooltip, profile convert link
        role("Visitor")
        pg.goto(BASE + "/login")
        expect(pg.get_by_label("Remember me")).not_to_be_checked()
        pg.get_by_role("link", name="get verified as an architect").hover()
        expect(pg.get_by_role("tooltip")).to_contain_text("licence is pending")
        role("Community member")
        pg.goto(BASE + "/profile")
        pg.get_by_role("link", name="Convert to an architect account").click()
        expect(pg.get_by_text("You’re converting your community account")).to_be_visible()
        step("intro close X; remember me; architect tooltip; convert to architect")

        # Demo drawer: Discussions tab lists every discussion by page; open and respond
        pg.evaluate("""() => {
          localStorage.setItem('isp-notes:/points', JSON.stringify([{ id: 'dz1', kind: 'discussion', fp: { tag: 'h1', text: 'Points and membership' }, text: 'Only paid members paid out?', replies: [] }]));
          localStorage.setItem('isp-notes:/space/s2~tabs', JSON.stringify([{ id: 'dz2', kind: 'discussion', fp: { tag: 'h1', text: 'Haveli' }, text: 'One diagram per space?', replies: [] }]));
        }""")
        pg.goto(BASE + "/browse")
        pg.reload()
        if pg.locator(".demo-drawer").count() == 0:
            pg.locator(".demo-pill").click()
        pg.get_by_role("tab", name=re.compile("^Discussions")).click()
        tp = pg.get_by_role("tabpanel")
        expect(tp.get_by_role("heading", name="Points and membership")).to_be_visible()
        expect(tp.get_by_role("heading", name="Space page")).to_be_visible()
        item = tp.locator(".demo-disc", has_text="One diagram per space?")
        item.get_by_role("button", name="Add a response to discussion 1").click()
        item.get_by_label("Response to discussion 1").fill("Keep one primary set.")
        tp.get_by_role("button", name="Save response").click()
        expect(tp.get_by_text("One diagram per space?")).to_have_count(0)          # moved out of "Needs a response"
        tp.get_by_role("button", name=re.compile("^All")).click()
        expect(tp.get_by_text("Keep one primary set.")).to_be_visible()
        tp.locator(".demo-disc-open", has_text="Only paid members paid out?").click()
        expect(pg).to_have_url(re.compile("#/points$"))
        expect(pg.locator(".nt-card[data-note-id=dz1]")).to_be_visible()
        pg.goto(BASE + "/space/s2")
        expect(pg.locator(".nt-card[data-note-id=dz2]")).to_contain_text("Keep one primary set.")
        pg.get_by_role("tab", name="Pages").click()
        pg.get_by_role("button", name="Turn off").click()
        pg.evaluate("() => { localStorage.removeItem('isp-notes:/points'); localStorage.removeItem('isp-notes:/space/s2~tabs'); }")
        step("demo drawer Discussions tab: grouped by page, open on page, respond inline")

        # round 15: names open profiles; experience date before "off site"
        role("Community member")
        pg.goto(BASE + "/space/s3")
        first = pg.locator("li.experience").first
        txt = first.locator(".row").first.inner_text()
        if "off site" in txt:
            assert txt.index("ago") < txt.index("off site"), txt
        pg.locator("li.experience .user-link", has_text="Community member 2").first.click()
        expect(pg).to_have_url(re.compile("#/member/u-c2$"))
        expect(pg.get_by_role("heading", name="Spaces documented")).to_be_visible()
        pg.goto(BASE + "/space/s3")
        pg.locator("li.experience .user-link", has_text="Architect B").first.click()
        expect(pg).to_have_url(re.compile("#/architect/u-a2$"))
        pg.screenshot(path="/home/claude/r15_member.png")
        step("user names open member profile / architect portfolio; date before off site")

        # round 16: login "Create an account" -> membership; nav order
        role("Visitor")
        pg.goto(BASE + "/login")
        pg.get_by_role("link", name="Create an account").click()
        expect(pg.get_by_role("heading", name="Free and paid membership")).to_be_visible()
        names = pg.locator(".header .nav a").all_inner_texts()
        assert names.index("Architect ranking") < names.index("Contests"), names
        step("login -> membership; Architect ranking before Contests")

        # round 18: full-width host form; two-choice location step; rate table from constants
        role("Paid account")
        pg.goto(BASE + "/contest/request")
        main_w = pg.locator("main").bounding_box()["width"]
        for lab in ["Which space?", "Brief", "Total you will fund"]:
            w = pg.locator(".field", has=pg.get_by_text(lab, exact=True)).first.bounding_box()["width"]
            assert w > main_w * 0.85, (lab, w, main_w)
        mw = pg.locator(".space-picker .map").bounding_box()
        assert mw["height"] >= 400 and mw["width"] > 450, mw
        pg.screenshot(path="/home/claude/r18_request.png", full_page=True)
        role("Community member")
        pg.goto(BASE + "/space/s4")
        pg.get_by_role("button", name=re.compile("(Add|Update) your experience")).first.click()
        dlg = pg.get_by_role("dialog")
        expect(dlg.get_by_role("button", name=re.compile("somewhere else"))).to_have_count(0)
        expect(dlg.get_by_role("button", name="Continue without location")).to_have_count(0)
        expect(dlg.locator("p.small.muted", has_text="Experiences posted on site")).to_be_visible()
        pg.screenshot(path="/home/claude/r18_location.png")
        dlg.get_by_role("button", name="Close").first.click()
        pg.goto(BASE + "/points")
        expect(pg.get_by_role("cell", name=re.compile("^Like"))).to_have_count(0)
        expect(pg.get_by_role("cell", name="3D model or scan upload")).to_have_count(0)   # round 32: the AI makes those
        step("host form full width with big map; location step has two choices; rate table matches rules")

        # round 19: pass-through-or-gather question, inline Optional markers, architect Contributions tab
        role("Community member")
        pg.goto(BASE + "/space/s3")
        expect(pg.locator(".synth-sub", has_text="Pass through or gather")).to_be_visible()
        expect(pg.locator(".space-header .badge, header .badge", has_text="Gathering spot").first).to_be_visible()
        pg.get_by_role("button", name=re.compile("(Add|Update) your experience")).first.click()
        dlg = pg.get_by_role("dialog")
        dlg.get_by_role("button", name="Share location: I’m here").click()
        dlg.get_by_label("Comments").fill("We sit on the steps and watch the bazaar.")
        dlg.get_by_role("button", name="Continue").click()
        use_q = dlg.get_by_role("group", name=re.compile("^Do people pass through here, or stay\\? Optional"))
        expect(use_q).to_be_visible()
        expect(dlg.get_by_role("group", name=re.compile("^What needs fixing most\\? Required"))).to_be_visible()
        expect(dlg.get_by_text("(required)")).to_have_count(0)
        expect(dlg.get_by_text("Optional.", exact=True)).to_have_count(0)
        expect(dlg.get_by_label("What should stay as it is? Optional")).to_be_visible()
        pg.screenshot(path="/home/claude/r19_questions.png")
        use_q.locator("label.chip", has_text="Became a gathering spot").click()
        dlg.get_by_role("group", name=re.compile("^What needs fixing most")).locator("label.chip", has_text="Seating").click()
        dlg.get_by_role("button", name="Continue").click()
        dlg.get_by_role("button", name=re.compile("(Post|Update) experience")).click()
        expect(pg.locator(".exp-answers dt", has_text="Pass through or gather").first).to_be_attached()   # folded under All answers
        expect(pg.get_by_text("(optional)")).to_have_count(0)
        pg.goto(BASE + "/browse")
        before = pg.locator("main .card-title").count()
        pg.get_by_label(re.compile("Gathering spots only")).check()
        pg.wait_for_timeout(100)
        after = pg.locator("main .card-title").count()
        assert 0 < after < before, (before, after)
        pg.goto(BASE + "/architect/u-a2")
        expect(pg.get_by_role("tab", name=re.compile("^Redesigns"))).to_have_attribute("aria-selected", "true")
        pg.get_by_role("tab", name=re.compile("^Contributions")).click()
        expect(pg).to_have_url(re.compile("tab=contributions"))
        expect(pg.get_by_role("heading", name="Spaces documented")).to_be_visible()
        expect(pg.get_by_role("heading", name="Experiences")).to_be_visible()
        expect(pg.locator(".dl dt", has_text="Experiences shared")).to_be_visible()
        pg.screenshot(path="/home/claude/r19_architect.png", full_page=True)
        step("gathering question + badge + filter; inline Optional/Required; architect Contributions tab")

        # round 20: Editorial theme, switched in Demo controls and reverted
        pg.goto(BASE + "/space/s2")
        assert pg.evaluate("document.documentElement.dataset.theme") is None
        radius_off = pg.locator(".btn-primary").first.evaluate("e => getComputedStyle(e).borderRadius")
        pg.locator(".demo-pill").click()
        pg.locator("#demo-theme").select_option("editorial")
        assert pg.evaluate("document.documentElement.dataset.theme") == "editorial"
        assert "serif" in pg.evaluate("getComputedStyle(document.documentElement).fontFamily")
        radius_on = pg.locator("main .btn-primary").first.evaluate("e => getComputedStyle(e).borderRadius")
        assert radius_on != radius_off and float(radius_on.replace("px", "")) > 100, (radius_off, radius_on)
        pg.reload()
        assert pg.evaluate("document.documentElement.dataset.theme") == "editorial"  # kept in this browser
        hdr = pg.locator(".header").bounding_box()
        assert hdr["height"] < 80, hdr  # nav stays on one line
        pg.locator("#demo-theme").select_option("grayscale")
        assert pg.evaluate("document.documentElement.dataset.theme") is None
        assert pg.locator("main .btn-primary").first.evaluate("e => getComputedStyle(e).borderRadius") == radius_off
        pg.locator(".demo-drawer").get_by_role("button", name="Close", exact=True).click()
        step("Editorial theme switches on from Demo controls, persists, and reverts to grayscale")

        # round 21: real map, reSpace name, link-style header items
        role("Architect")
        pg.goto(BASE + "/")
        expect(pg.locator(".map-hero .leaflet-container")).to_be_visible()
        expect(pg.locator(".map-hero .leaflet-control-attribution")).to_contain_text("OpenStreetMap")
        expect(pg.get_by_text("Map placeholder")).to_have_count(0)
        boxes = [b for b in (pg.locator(".map-hero .pin").nth(i).bounding_box() for i in range(pg.locator(".map-hero .pin").count())) if b]
        assert len(boxes) >= 8 and len({(round(b["x"]), round(b["y"])) for b in boxes}) == len(boxes), boxes
        expect(pg.locator(".header .brand")).to_have_text("reSPACE")
        assert "reSPACE" in pg.title()
        for loc in [pg.locator(".header .menu-wrap > button").first, pg.locator(".header .menu-wrap > button").last]:
            cls = loc.get_attribute("class")
            assert "header-link" in cls and "btn" not in cls.split(), cls
            assert loc.evaluate("e => getComputedStyle(e).borderTopWidth") == "0px"
        pg.locator(".header .menu-wrap > button").last.click()
        expect(pg.locator(".header .menu")).to_be_visible()
        pg.keyboard.press("Escape")
        pg.screenshot(path="/home/claude/r21_landing.png")
        step("real Leaflet map with attribution and separated pins; reSpace name; header items look like links")

        # round 22: Jawahar Kala Kendra kund with a real photo and spatial diagram
        role("Community member")
        pg.goto(BASE + "/space/s16")
        expect(pg.get_by_role("heading", name="Amphitheatre, Jawahar Kala Kendra")).to_be_visible()
        expect(pg.locator(".space-head-photo img")).to_have_attribute("src", re.compile("demo/jkk-kund-steps.jpg$"))
        pg.wait_for_function("() => { const i = document.querySelector('.space-head-photo img'); return i && i.complete && i.naturalWidth > 0; }")
        expect(pg.get_by_text("Charles Correa (architect)")).to_be_visible()
        expect(pg.locator(".exp-photo img[src*='jkk-kund-steps']")).to_have_count(1)
        # round 29: the other members' experiences carry Sam's photos of the place
        expect(pg.locator(".exp-photo img[src*='demo/jkk/']").first).to_be_visible()
        assert pg.locator(".exp-photo img[src*='demo/jkk/']").count() >= 6
        pg.get_by_role("button", name="See all 8 photos").click()
        expect(pg.get_by_role("dialog")).to_contain_text("Photo 3 of 8")
        pg.get_by_role("dialog").get_by_role("button", name="Next").click()
        expect(pg.get_by_role("dialog")).to_contain_text("Photo 4 of 8")
        expect(pg.get_by_role("dialog").locator("img")).to_have_attribute("src", re.compile("demo/jkk/"))
        pg.keyboard.press("Escape")
        expect(pg.get_by_text("Red sandstone steps and walls, white marble coping")).to_be_visible()
        pg.screenshot(path="/home/claude/r22_space.png", full_page=True)
        pg.get_by_role("tab", name=re.compile("^Base Library")).click()
        dimg = pg.locator(".diagram-real img")
        expect(dimg).to_have_attribute("src", re.compile("jkk-spatial-diagram.png$"))
        dimg.scroll_into_view_if_needed()
        pg.wait_for_function("() => { const i = document.querySelector('.diagram-real img'); return i && i.complete && i.naturalWidth > 0; }")
        pg.screenshot(path="/home/claude/r22_diagram.png", full_page=True)
        pg.goto(BASE + "/browse")
        pg.get_by_label("Search").fill("Jawahar")
        expect(pg.locator("main a.card")).to_have_count(1)   # the gallery (round 25) doesn't say Jawahar (round 27)
        expect(pg.locator("main a.card", has_text="Amphitheatre, Jawahar").locator("img")).to_have_attribute("src", re.compile("jkk-kund-steps"))
        step("JKK kund: real photo on header, card and experience; real diagram in the Base Library")

        # rounds 23-24: Jawahar Kala Kendra walkthrough, start to finish (Demo controls › Walkthrough)
        pg.goto(BASE + "/browse")
        drawer = pg.locator(".demo-drawer")
        nxt = drawer.locator(".wt-next")
        def open_wt():
            if pg.locator(".demo-pill").count(): pg.locator(".demo-pill").click()
            drawer.get_by_role("tab", name="Walkthrough").click()
        def shot(n): pg.screenshot(path=f"/home/claude/r24_{n}.png", full_page=True)
        def switch(who):  # round 26: switching lands on the map as that user
            nxt.get_by_role("button", name=f"Switch to {who} user").click()
            expect(pg).to_have_url(re.compile(r"#/$"))
        def document(name=None):
            expect(nxt).to_contain_text(re.compile("Documents the amphitheatre", re.I))
            switch("community member")
            pg.locator("#map-q").fill("Jawahar")
            expect(pg.locator(".map-search")).to_contain_text("No space called “Jawahar” yet.")
            pg.locator(".map-search").get_by_role("button", name="Add this place").click()
            expect(pg).to_have_url(re.compile("#/space/new"))
            (pg.locator(".demo-pill").click() if pg.locator(".demo-drawer").count() == 0 else None); pg.locator("#demo-tab-walkthrough").click(); pg.locator(".demo-page-actions").get_by_role("button", name=re.compile("Use the Jawahar Kala Kendra photo")).click()   # round 51: in Demo controls
            expect(pg.locator(".photo-tile img")).to_have_attribute("src", re.compile("jkk-kund-steps"))
            expect(pg.get_by_text("at Jawahar Kala Kendra, JLN Marg")).to_be_visible()
            pg.get_by_role("button", name="Continue").click()
            # round 25: a real map under the area, and the gallery next door overlaps it
            expect(pg.locator(".area-map .area-base.leaflet-container")).to_have_count(1)
            expect(pg.locator(".area-map")).not_to_contain_text("Map placeholder")
            pin = pg.get_by_role("button", name=re.compile(r"^1\. Shaded gallery on the north side of the amphitheatre"))
            pin.click()
            pg.get_by_label("How does it relate to your space?").select_option("overlap")
            expect(pin).to_have_attribute("aria-label", re.compile("marked: They share part of the area"))
            shot("area_real_map")
            pg.get_by_role("button", name="Continue").click()
            pg.locator(".demo-pill").click() if pg.locator(".demo-drawer").count() == 0 else None; pg.locator("#demo-tab-walkthrough").click(); pg.locator(".demo-page-actions").get_by_role("button", name=re.compile("Fill with Jawahar Kala Kendra details")).click()   # round 52: Walkthrough tab
            expect(pg.get_by_label("Name of the space")).to_have_value("Amphitheatre, Jawahar Kala Kendra")
            if name: pg.get_by_label("Name of the space").fill(name)
            pg.get_by_role("button", name="Review").click()
            pg.get_by_role("button", name="Submit space").click()
            expect(pg.get_by_role("heading", name=name or "Amphitheatre, Jawahar Kala Kendra")).to_be_visible()
            return re.search(r"#/space/([^?]+)", pg.url).group(1)

        open_wt()
        drawer.get_by_role("button", name="Start the walkthrough").click()
        assert pg.evaluate("location.hash") in ("#/", "")
        expect(drawer.locator(".wt-step")).to_have_count(13)
        # an existing member: no sign-up step
        expect(pg.locator(".header")).to_contain_text("Community member 1")
        shot("00_start")
        pg.goto(BASE + "/browse"); pg.get_by_label("Search").fill("Jawahar")
        expect(pg.locator("main a.card")).to_have_count(0)   # nothing at Jawahar Kala Kendra yet

        # 1 document
        sid = document()
        expect(pg.locator(".space-head-photo img")).to_have_attribute("src", re.compile("jkk-kund-steps"))
        expect(pg.locator("img[src*='demo/jkk/']")).to_have_count(0)   # round 29: not before others add experiences
        shot("01_pending")

        # 2 approve
        expect(nxt).to_contain_text(re.compile("Approves it", re.I))
        expect(nxt.get_by_role("button", name=re.compile("Fast forward"))).to_be_visible()
        nxt.get_by_role("button", name=re.compile("Two other architects vote yes")).click()
        switch("moderator")
        pg.locator(".header").get_by_role("link", name=re.compile("^Approvals")).click()
        pg.locator("tr", has_text="Amphitheatre, Jawahar").get_by_role("link", name="Review").click()
        aside = pg.locator(".review-aside")
        approve_ticks(aside)
        aside.get_by_role("button", name="Submit vote: approve").click()
        expect(aside.get_by_text(re.compile(r"^Approved: \d+ of \d+ reviewers said yes\.$"))).to_be_visible()

        # 3 experiences + votes; the AI builds the Base Library (round 32)
        expect(nxt).to_contain_text(re.compile("the AI builds the Base Library", re.I))
        switch("architect")
        pg.goto(BASE + f"/space/{sid}?tab=library")
        expect(pg.locator(".diagram-real img")).to_have_count(0)            # nothing until others add photos
        pg.get_by_role("tab", name=re.compile("^Experiences")).click()
        pg.get_by_role("button", name="Add your experience").click()
        dlg = pg.get_by_role("dialog")
        dlg.get_by_role("button", name="Share location: I’m here").click()
        dlg.get_by_label("Comments").fill("Measured the steps: risers are uneven, about 30 to 45 cm.")
        dlg.get_by_role("button", name=re.compile("Add sample file")).click()   # a drawing travels with the experience
        dlg.get_by_role("button", name="Continue").click()
        dlg.get_by_role("group", name=re.compile("^What needs fixing most")).locator("label.chip", has_text="Shade").click()
        dlg.get_by_role("button", name="Continue").click()
        dlg.locator("label.scale-step", has_text=re.compile(r"^7$")).click()
        dlg.locator("label.chip", has_text="Underutilized").click()
        dlg.get_by_role("button", name=re.compile("Post experience")).click()
        expect(pg.locator(".experience", has_text="Measured the steps")).to_contain_text("spatial-diagram.pdf")
        nxt.get_by_role("button", name=re.compile("Other members add their experiences")).click()
        expect(pg).to_have_url(re.compile(f"#/space/{sid}\\?tab=experience"))
        expect(pg.get_by_role("tab", name=re.compile("^Experiences"))).to_have_attribute("aria-selected", "true")
        shot("02_fast_forward")
        assert pg.locator(".exp-photo img[src*='demo/jkk/']").count() >= 6
        pg.get_by_role("button", name="See all 8 photos").click()
        expect(pg.get_by_role("dialog")).to_contain_text("Photo 3 of 8")
        pg.get_by_role("dialog").get_by_role("button", name="Next").click()
        expect(pg.get_by_role("dialog")).to_contain_text("Photo 4 of 8")
        expect(pg.get_by_role("dialog").locator("img")).to_have_attribute("src", re.compile("demo/jkk/"))
        pg.keyboard.press("Escape")   # round 29: others' photos arrive with their experiences
        pg.get_by_role("tab", name=re.compile("^Base Library")).click()
        expect(pg.locator(".diagram-real img")).to_have_attribute("src", re.compile("jkk-spatial-diagram"))
        expect(pg.get_by_role("button", name="Download 3D model (free)")).to_be_visible()
        pg.get_by_role("tab", name=re.compile("^Experiences")).click()
        expect(pg.locator(".vote-line")).not_to_contain_text(re.compile(r"^\s*[0-9]\b"))

        # 4 request: switch to the local authority; the kund is already picked
        expect(nxt).to_contain_text(re.compile("Asks to host a contest", re.I))
        switch("local authority")
        pg.goto(BASE + f"/contest/request?space={sid}")
        expect(pg.locator(".space-picker")).to_contain_text("Jawahar")
        pg.get_by_label("Brief").fill("Make the kund usable every day: shade, air and seating.")
        pg.get_by_label("Total you will fund").fill("6000")
        pg.get_by_label("Payment to each shortlisted architect").fill("400")
        pg.get_by_label(re.compile("Judging criteria")).fill("Keeps the open centre\nShade at midday\nBuildable")
        shot("03_request")
        pg.get_by_role("button", name="Send request").click()
        expect(pg.get_by_role("heading", name="Request sent")).to_be_visible()

        # 5 team approval, skipped
        expect(nxt).to_contain_text(re.compile("Approves the request", re.I))
        nxt.get_by_role("button", name="Skip past approval").click()
        expect(pg).to_have_url(re.compile(r"#/contest/c-[^/]+$"))   # round 34: lands on the new contest's page
        expect(pg.get_by_role("heading", name=re.compile("^Redesign the Amphitheatre"))).to_be_visible()
        pg.goto(BASE + "/contributions#hosted")
        expect(pg.locator("#hosted tr", has_text="Redesign the Amphitheatre").get_by_text("Open for entries")).to_be_visible()
        shot("04_contest_open")

        # 6 round 1 concepts, skipped; the host sees the entries
        expect(nxt).to_contain_text(re.compile("Send round 1 concepts", re.I))
        nxt.get_by_role("button", name=re.compile("Skip to the entries")).click()
        expect(pg).to_have_url(re.compile(r"#/$"))   # round 33: lands on the map as the host
        # round 33: the contest shows on the space's page and card
        pg.goto(BASE + f"/space/{sid}")
        expect(pg.locator(".space-head .badge", has_text=re.compile("Contest"))).to_be_visible()
        clink = pg.locator(".space-head").get_by_role("link", name=re.compile("^Redesign the Amphitheatre"))
        cid = re.search(r"#/contest/([^/?]+)", clink.get_attribute("href") if clink.get_attribute("href").startswith("#") else "#" + clink.get_attribute("href")).group(1)
        pg.goto(BASE + "/browse"); pg.get_by_label("Search").fill("Amphitheatre")
        expect(pg.locator("main a.card", has_text="Amphitheatre, Jawahar").locator(".badge", has_text=re.compile("Contest"))).to_be_visible()
        pg.goto(BASE + f"/contest/{cid}/judge")
        expect(pg.get_by_role("heading", name=re.compile("^Pick the shortlist"))).to_be_visible()
        for t in ["Jaali canopy", "Shade sails", "cooling channel"]:
            expect(pg.get_by_role("button", name=re.compile(t))).to_be_visible()
        shot("05_host_sees_entries")

        # 7 shortlist
        expect(nxt).to_contain_text(re.compile("picks the shortlist", re.I))
        for t in ["Jaali canopy", "Shade sails"]:
            pg.get_by_role("button", name=re.compile(t)).click()
            pg.get_by_text("Add to the shortlist").click()
        pg.get_by_role("button", name=re.compile(r"Confirm shortlist \(2\)")).click()
        pg.get_by_role("dialog").get_by_role("button", name="Confirm shortlist").click()
        expect(pg.get_by_role("heading", name="Round 2 is under way")).to_be_visible()

        # 8 proposals
        expect(nxt).to_contain_text(re.compile("Hand in full proposals", re.I))
        switch("architect")
        pg.goto(BASE + f"/contest/{cid}/enter")
        expect(pg.get_by_text("Bill of quantities", exact=True)).to_be_visible()
        walk_action("drawings")
        pg.locator("main").get_by_role("button", name="Submit proposal").click()
        expect(pg.get_by_text("Add your bill of quantities.")).to_be_visible()                 # round 50: required
        walk_action("bill of quantities")
        cb = pg.get_by_role("checkbox")
        if cb.count(): cb.last.check()
        pg.locator("main").get_by_role("button", name=re.compile("submit", re.I)).last.click()
        nxt.get_by_role("button", name=re.compile("rest of the shortlist")).click()
        expect(pg).to_have_url(re.compile(f"#/contest/{cid}/judge$"))   # round 31: lands on judging as the host
        expect(pg.get_by_role("heading", name="Round 2 is under way")).to_be_visible()
        nxt.get_by_role("button", name=re.compile("Skip to the round 2 deadline")).click()
        expect(pg).to_have_url(re.compile(f"#/contest/{cid}/judge$"))
        expect(pg.get_by_role("heading", name=re.compile("^Pick the winner"))).to_be_visible()

        # 9 winner
        expect(nxt).to_contain_text(re.compile("picks a winner", re.I))
        switch("local authority")
        pg.goto(BASE + f"/contest/{cid}/judge")
        expect(pg.get_by_role("heading", name=re.compile("^Pick the winner"))).to_be_visible()
        pg.get_by_role("button", name=re.compile("Jaali canopy")).click()
        for row in pg.locator(".score-row").all(): row.locator("input").nth(4).check()
        pg.get_by_text("Pick this proposal as the winner").click()
        pg.get_by_role("button", name="Announce winner").click()
        pg.get_by_role("dialog").get_by_role("button", name="Announce winner").click()
        expect(pg.get_by_role("heading", name=re.compile("Winner announced: Jaali canopy"))).to_be_visible()

        # 10 the local authority builds it
        expect(nxt).to_contain_text(re.compile("Local authority builds it", re.I))
        switch("local authority")
        pg.goto(BASE + f"/contest/{cid}")
        pg.get_by_role("button", name="Mark as built").click()
        expect(pg.locator("main .note", has_text="You marked this as built")).to_be_visible()
        shot("06_marked_built")

        # 11 a community member reports the build
        expect(nxt).to_contain_text(re.compile("reports the build", re.I))
        switch("community member")
        pg.goto(BASE + f"/space/{sid}")
        pg.get_by_role("button", name=re.compile("^Options")).click()
        pg.get_by_role("button", name="Report an update").click()
        dlg = pg.get_by_role("dialog")
        expect(dlg.get_by_role("checkbox")).to_have_count(0)   # round 32: the reporter isn't asked; the moderator decides
        dlg.get_by_label(re.compile("What changed")).fill("The jaali canopy is up over the top steps; it’s shaded at noon now.")
        dlg.get_by_role("button", name="Take a photo").click()
        shot("07_report_build")
        dlg.get_by_role("button", name="Submit update").click()
        dlg.get_by_role("button", name="Done").click()

        # 12 confirm
        expect(nxt).to_contain_text(re.compile("Confirms", re.I))
        switch("moderator")
        pg.goto(BASE + "/moderation")
        pg.locator(".header").get_by_role("link", name=re.compile("^Approvals")).click()
        row = pg.locator("tr", has_text="A winning design here was marked built")
        expect(row).to_contain_text("One moderator decides")
        row.get_by_role("link", name="Review").click()
        expect(pg.get_by_text("jaali canopy is up")).to_be_visible()
        pg.get_by_role("button", name="Confirm update and archive").click()
        expect(pg.get_by_role("alert")).to_contain_text("Say whether this is the build")   # the moderator must answer
        pg.get_by_role("radio", name="Yes, it’s that build").check()
        c0 = pg.evaluate("window.__confetti || 0")
        pg.get_by_role("button", name="Confirm update and archive").click()
        expect(pg).to_have_url(re.compile(r"#/space/"))
        assert pg.evaluate("window.__confetti || 0") == c0 + 1   # round 38: confetti for the build
        expect(pg.locator(".space-head .badge", has_text="Redesigned")).to_be_visible()
        expect(pg.locator(".space-head-photo img")).to_have_attribute("src", re.compile("open-square-lawn"))   # round 55: a different photo after the update
        expect(pg.locator(".space-head").get_by_text(re.compile("built from “Jaali canopy"))).to_be_visible()
        # round 40: the site-wide winner banner now says it was rebuilt, and links to the redesign
        wb = pg.locator(".winner-banner")
        expect(wb).to_contain_text("has been rebuilt from “Jaali canopy")
        expect(wb.get_by_role("link", name="View redesign")).to_have_attribute("href", re.compile(r"#/contest/"))
        expect(pg.locator(".vote-line")).to_contain_text("No ratings yet")        # new round, reset
        shot("08_redesigned")

        # 13 new experience
        expect(nxt).to_contain_text(re.compile("first experience of the new round", re.I))
        switch("community member")
        pg.goto(BASE + f"/space/{sid}")
        pg.get_by_role("button", name=re.compile("Add your experience")).first.click()
        dlg = pg.get_by_role("dialog")
        dlg.get_by_role("button", name="Share location: I’m here").click()
        dlg.get_by_label("Comments").fill("The new canopy makes the top steps usable at noon.")
        dlg.get_by_role("button", name="Continue").click()
        dlg.get_by_role("group", name=re.compile("^What needs fixing most")).locator("label.chip", has_text="Nothing needs fixing").click()
        dlg.get_by_role("button", name="Continue").click()
        dlg.locator("label.scale-step", has_text=re.compile(r"^2$")).click()
        dlg.get_by_role("button", name=re.compile("Post experience")).click()
        expect(drawer.locator(".wt-done")).to_have_count(13)
        shot("09_done")

        # Start again: fast forward straight from the approval step
        drawer.get_by_role("button", name="Start again").click()
        document()
        nxt.get_by_role("button", name=re.compile("Fast forward")).click()
        expect(pg.locator(".exp-photo img[src*='demo/jkk/']").first).to_be_visible()
        expect(nxt).to_contain_text(re.compile("Asks to host a contest", re.I))
        expect(drawer.locator(".wt-done")).to_have_count(3)
        pg.get_by_role("tab", name=re.compile(r"^Redesigns \(1\)")).click()                     # round 53: a redesign after fast forward
        expect(pg.locator(".tabpanel")).to_contain_text("Fabric shade and stepped seating for the kund")
        # round 28: a space documented under another name still counts as the kund
        drawer.get_by_role("button", name="Start again").click()
        document("Stepped theatre at the arts centre")
        expect(drawer.locator(".wt-done")).to_have_count(1)
        expect(nxt.get_by_role("button", name="Switch to moderator user")).to_be_visible()
        # round 28: select any step to jump there; earlier steps are done for you
        labels = ["community member", "moderator", "architect", "local authority", "local authority", "architect", "local authority", "architect", "local authority", "local authority", "community member", "moderator", "community member"]
        for i in [12, 2, 6, 9, 0, 11, 4, 8, 10, 1, 3, 5, 7]:
            drawer.locator(".wt-step").nth(i).locator(".wt-jump").click()
            expect(drawer.locator(".wt-done")).to_have_count(i)
            expect(drawer.locator(".wt-step").nth(i)).to_have_class(re.compile("wt-next"))
            expect(pg).to_have_url(re.compile(r"#/$"))
            expect(nxt.get_by_role("button", name=f"Switch to {labels[i]} user")).to_be_visible()
        shot("jump_step8")
        drawer.locator(".wt-step").nth(12).locator(".wt-jump").click()
        pg.goto(BASE + "/browse"); pg.get_by_label("Search").fill("Amphitheatre, Jawahar")
        pg.locator("main a.card").first.click()
        expect(pg.locator(".space-head .badge", has_text="Redesigned")).to_be_visible()
        open_wt()
        drawer.get_by_role("tab", name="Pages").click()
        drawer.get_by_role("button", name="Close", exact=True).click()
        step("JKK walkthrough (round 24): existing member, fast forward, switch to local authority, skip team approval, skip to entries, mark built, member reports build, redesigned + archive, new round")

        # round 25: accent "Ready to judge", lighter banner, real photo on review, sign-up -> landing
        role("Paid account / co-host")
        pg.goto(BASE + "/contest/c2")
        badge = pg.locator("main .badge", has_text="Ready to judge").first
        expect(badge).to_have_class(re.compile("badge-accent"))
        assert badge.evaluate("b => getComputedStyle(b).backgroundColor") == "rgb(26, 86, 219)"
        pg.goto(BASE + "/contributions#hosted")
        expect(pg.locator("#hosted .badge-accent", has_text="Ready to judge").first).to_be_visible()
        role("Community member")
        pg.goto(BASE + "/space/new")
        pg.locator(".demo-pill").click() if pg.locator(".demo-drawer").count() == 0 else None; pg.locator("#demo-tab-walkthrough").click(); pg.locator(".demo-page-actions").get_by_role("button", name=re.compile("Use the Jawahar Kala Kendra photo")).click(); pg.locator(".demo-drawer").get_by_role("button", name="Close", exact=True).click()   # round 51: in Demo controls
        pg.get_by_role("button", name="Continue").click()
        pg.get_by_role("button", name=re.compile(r"^1\. ")).click()
        pg.get_by_label("How does it relate to your space?").select_option("child")
        pg.get_by_role("button", name=re.compile(r"^2\. ")).click()
        pg.get_by_label("How does it relate to your space?").select_option("overlap")
        pg.get_by_role("button", name="Continue").click()
        pg.locator(".demo-pill").click() if pg.locator(".demo-drawer").count() == 0 else None; pg.locator("#demo-tab-walkthrough").click(); pg.locator(".demo-page-actions").get_by_role("button", name=re.compile("Fill with Jawahar Kala Kendra details")).click()   # round 52: Walkthrough tab
        pg.get_by_label("Name of the space").fill("Kund steps, east side, Jawahar Kala Kendra")
        pg.get_by_role("button", name="Review").click()
        pg.get_by_role("button", name="Submit space").click()
        banner = pg.locator(".banner")
        expect(banner).to_contain_text("Survey submitted")
        expect(banner.locator(".notice-icon")).to_be_visible()                     # round 46: Stitch success alert, not the blue banner
        pg.screenshot(path="/home/claude/r25_banner.png")
        sid25 = re.search(r"#/space/([^?]+)", pg.url).group(1)
        role("Moderator")
        pg.goto(BASE + f"/moderation/{sid25}")
        expect(pg.locator("main .imgbox-real img").first).to_have_attribute("src", re.compile("jkk-kund-steps"))
        pg.screenshot(path="/home/claude/r25_review.png")
        role("Visitor")
        pg.goto(BASE + "/signup")
        pg.get_by_label("Name").fill("Asha")
        pg.get_by_label("Email").fill("asha@example.com")
        pg.get_by_label("Password").fill("password123")
        pg.get_by_role("button", name="Create account").click()
        expect(pg).to_have_url(re.compile(r"#/$"))
        step("accent Ready to judge; light-blue Space submitted banner; real photo on Review a space; sign-up lands on the landing page; real map + gallery overlap on Area")

        # round 30: Archived only shows once a space has an earlier round
        role("Community member")
        pg.goto(BASE + "/space/s3")
        expect(pg.get_by_role("tab", name=re.compile("^Experiences"))).to_be_visible()
        expect(pg.get_by_role("tab", name=re.compile("^Archived"))).to_have_count(0)
        pg.goto(BASE + "/space/s3?tab=archived")
        expect(pg.get_by_role("tab", name=re.compile("^Experiences"))).to_have_attribute("aria-selected", "true")
        pg.goto(BASE + "/space/s2")
        expect(pg.get_by_role("tab", name="Archived (1)")).to_be_visible()
        step("Archived tab only on spaces with an earlier round")

        # round 32: Upload redesign in the space header; a picture in the overlap popover
        role("Architect")
        pg.goto(BASE + "/space/s6")
        pg.locator(".space-head").get_by_role("link", name="Upload redesign").click()
        expect(pg).to_have_url(re.compile("#/space/s6/upload-redesign"))
        role("Community member")
        pg.goto(BASE + "/space/s3")
        pg.locator(".space-head").get_by_role("link", name="Upload redesign").click()
        expect(pg).to_have_url(re.compile("#/architects"))   # only architects upload: verify first
        pg.goto(BASE + "/space/new")
        pg.locator(".demo-pill").click() if pg.locator(".demo-drawer").count() == 0 else None; pg.locator("#demo-tab-walkthrough").click(); pg.locator(".demo-page-actions").get_by_role("button", name=re.compile("Use the Jawahar Kala Kendra photo")).click(); pg.locator(".demo-drawer").get_by_role("button", name="Close", exact=True).click()   # round 51: in Demo controls
        pg.get_by_role("button", name="Continue").click()
        pg.get_by_role("button", name=re.compile(r"^\d+\. Shaded gallery")).click()
        expect(pg.locator(".map-popover img")).to_have_attribute("src", re.compile("passage-into-court"))
        pg.screenshot(path="/home/claude/r32_popover.png")
        step("Upload redesign in the header (verification for non-architects); overlap popover shows a photo")

        # round 33: non-architects see Submit an entry too, and go to verification
        role("Community member")
        pg.goto(BASE + "/contest/c3")
        pg.locator("aside").get_by_role("link", name="Submit an entry").click()
        expect(pg).to_have_url(re.compile("#/architects"))
        step("contest page: Submit an entry for everyone; non-architects verify first")

        # round 36: Exa, Capacity (flipped to light) and Figma themes
        pg.goto(BASE + "/space/s2")
        pg.locator(".demo-pill").click()
        opts = pg.locator("#demo-theme option").evaluate_all("os => os.map(o => o.value)")
        assert opts == ["grayscale", "monograph", "capacity", "figma", "", "editorial", "exa"], opts  # "" is the divider
        assert pg.locator("#demo-theme option").nth(4).evaluate("o => o.disabled")
        bgs = {}
        for t in ["exa", "capacity", "figma"]:
            pg.locator("#demo-theme").select_option(t)
            assert pg.evaluate("document.documentElement.dataset.theme") == t
            bgs[t] = pg.evaluate("getComputedStyle(document.documentElement).backgroundColor")
            hdr = pg.locator(".header").bounding_box()
            assert hdr["height"] < 80, (t, hdr)  # nav stays on one line
            # every theme keeps dark text on a light page
            ink = pg.evaluate("getComputedStyle(document.documentElement).color")
            assert ink in ("rgb(17, 24, 39)", "rgb(9, 9, 11)", "rgb(0, 0, 0)"), (t, ink)
        assert len(set(bgs.values())) == 3, bgs
        assert bgs["capacity"] == "rgb(250, 250, 250)", bgs  # light, not the source's near-black
        pg.locator("#demo-theme").select_option("capacity")
        pg.wait_for_timeout(400)  # let the button colour transition finish
        btn = pg.locator("main .btn-primary").first
        assert btn.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(0, 71, 171)"  # cobalt
        assert btn.evaluate("e => getComputedStyle(e).color") == "rgb(255, 255, 255)"
        assert "serif" in pg.locator("h1").first.evaluate("e => getComputedStyle(e).fontFamily")
        pg.locator("#demo-theme").select_option("figma")
        assert pg.locator(".tabs .tab").first.evaluate("e => getComputedStyle(e).textTransform") == "uppercase"
        assert pg.locator("h1").first.evaluate("e => getComputedStyle(e).fontWeight") == "400"
        pg.locator("#demo-theme").select_option("exa")
        pg.reload()
        assert pg.evaluate("document.documentElement.dataset.theme") == "exa"  # kept in this browser
        assert pg.locator(".footer").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(24, 24, 21)"
        pg.locator("#demo-theme").select_option("grayscale")
        assert pg.evaluate("document.documentElement.dataset.theme") is None
        pg.locator(".demo-drawer").get_by_role("button", name="Close", exact=True).click()
        step("Capacity (cobalt) and Figma first, Editorial and Exa below a divider; all switch on and revert")

        # round 38: winner gets confetti on their home page once; Edit redesign; reduced motion
        open_wt()
        wt = pg.locator(".demo-drawer")
        wt.get_by_role("button", name=re.compile("^(Start the walkthrough|Start again)$")).first.click()
        wt.locator(".wt-step").nth(9).locator(".wt-jump").click()        # winner picked (Architect A)
        wt.get_by_role("tab", name="Pages").click()
        c0 = pg.evaluate("window.__confetti || 0")
        role("Architect")                                               # signing in lands on the home page
        pg.goto(BASE + "/browse"); pg.goto(BASE + "/")
        expect(pg.locator(".toast", has_text="You won")).to_be_visible()
        assert pg.evaluate("window.__confetti || 0") == c0 + 1
        pg.goto(BASE + "/browse"); pg.goto(BASE + "/")
        pg.wait_for_timeout(300)
        assert pg.evaluate("window.__confetti || 0") == c0 + 1   # only once
        role("Moderator")                                               # Architect B didn't win
        pg.goto(BASE + "/browse"); pg.goto(BASE + "/")
        pg.wait_for_timeout(300)
        assert pg.evaluate("window.__confetti || 0") == c0 + 1
        open_wt()
        wt.get_by_role("button", name="Start again").click()
        wt.get_by_role("tab", name="Pages").click()
        role("Architect")
        pg.goto(BASE + "/space/s2")
        pg.locator(".space-head").get_by_role("button", name="Edit redesign").click()
        expect(pg.get_by_role("dialog", name="Edit redesign")).to_be_visible()
        expect(pg.get_by_role("dialog").get_by_label("Title")).not_to_have_value("")
        pg.get_by_role("dialog").get_by_role("button", name="Cancel").click()
        pg.emulate_media(reduced_motion="reduce")
        pg.evaluate("window.dispatchEvent(new CustomEvent('respace:confetti'))")
        pg.wait_for_timeout(300)
        expect(pg.locator(".confetti-layer")).to_be_hidden()            # nothing plays
        pg.emulate_media(reduced_motion="no-preference")
        pg.evaluate("window.dispatchEvent(new CustomEvent('respace:confetti'))")
        expect(pg.locator(".confetti-layer svg")).to_have_count(1)
        expect(pg.locator(".confetti-layer")).to_be_hidden(timeout=6000)   # clears itself
        step("Confetti: winner's home page once, Edit redesign opens the editor, none with reduced motion")

        # round 39: Monograph theme (Sam's Stitch DESIGN.md)
        pg.goto(BASE + "/space/s17")   # has a real photo; the walkthrough above removed s16
        panel(True)
        pg.locator("#demo-theme").select_option("monograph")
        panel(False)
        assert pg.evaluate("document.documentElement.dataset.theme") == "monograph"
        pg.wait_for_function("() => document.fonts.check('600 16px \"Space Grotesk\"') && document.fonts.check('16px \"Hanken Grotesk\"')")
        h1 = pg.locator("h1").first
        assert "Space Grotesk" in h1.evaluate("e => getComputedStyle(e).fontFamily")
        assert "Hanken Grotesk" in pg.evaluate("getComputedStyle(document.body).fontFamily")
        assert pg.evaluate("getComputedStyle(document.documentElement).backgroundColor") == "rgb(255, 255, 255)"
        btn = pg.locator(".space-head .btn-primary").first; pg.mouse.move(0, 0); pg.wait_for_timeout(250)
        assert btn.evaluate("e => getComputedStyle(e).borderRadius") == "0px"
        _bg = btn.evaluate("e => getComputedStyle(e).backgroundColor"); assert _bg == "rgb(9, 9, 11)", (_bg, btn.inner_text(), btn.get_attribute("class"))
        tab = pg.locator(".tabs .tab").first
        assert "JetBrains Mono" in tab.evaluate("e => getComputedStyle(e).fontFamily")
        assert tab.evaluate("e => getComputedStyle(e).textTransform") == "uppercase"
        assert "grayscale" not in pg.locator(".imgbox img").first.evaluate("e => getComputedStyle(e).filter")   # round 40: photos in colour
        assert pg.locator(".header").bounding_box()["height"] < 80
        role("Moderator"); pg.goto(BASE + "/moderation")   # round 42: only moderator-level architects see the list
        tally = pg.locator(".tally").first.bounding_box(); card = pg.locator(".tally").first.locator("xpath=..").bounding_box()
        assert tally["x"] + tally["width"] <= card["x"] + card["width"] + 1   # the 10-box meter fits its card
        pg.goto(BASE + "/")
        pins = pg.locator(".pin")
        if pins.count(): assert pins.first.locator(".pin-shape").count() == 1   # pins stay curved (teardrop drawn in SVG since round 57)
        panel(True)
        pg.locator("#demo-theme").select_option("grayscale")
        panel(False)
        step("Monograph theme: Space Grotesk, Hanken Grotesk, JetBrains Mono, 0px corners, photos in colour, round pins")

        # round 40: layout from the annotated Monograph mockups (every theme)
        role("Architect")
        pg.goto(BASE + "/")
        # landing: map card beside the pin, How a space gets better, record cards, no sort control
        pg.get_by_label("Search for a space").fill("Chand Pol")
        pg.locator(".map-search .result-btn").first.click()
        card = pg.locator(".map-card")
        expect(card).to_contain_text("Chand Pol Bazaar")
        expect(card).to_contain_text("Status: Contest open")
        expect(card).not_to_contain_text("View record")
        expect(pg.locator(".map-search a.card")).to_have_count(0)            # the card moved onto the map
        expect(pg.locator(".steps-row .step-num")).to_have_text(["01", "02", "03", "04"])
        expect(pg.locator(".steps-row li .card")).to_have_count(0)           # no inner card
        recent = pg.locator("section[aria-labelledby='recent-heading'] a.card-record")
        expect(recent).to_have_count(3)
        expect(recent.first.locator(".record-votes")).to_contain_text(re.compile(r"(\d+% want an upgrade|No ratings yet)"))
        expect(recent.first.locator(".record-link")).to_have_count(0)
        expect(pg.locator("main").get_by_label("Sort by")).to_have_count(0)
        # browse: type chips filter, sort by most recent
        pg.goto(BASE + "/browse")
        pg.locator(".type-chips label.chip", has_text="Stepwell").click()
        cards = pg.locator("main a.card-record")
        expect(cards.first).to_contain_text("Stepwell")
        assert all("stepwell" in t.lower() for t in cards.locator(".record-kicker").all_inner_texts())
        pg.get_by_label("Sort by").select_option("recent")
        pg.locator(".type-chips label.chip").first.click()
        # space page: actions under the location, photo credit, numbered tabs, contest box, consensus rule
        pg.goto(BASE + "/space/s2")
        loc = pg.locator(".space-head-text p.muted").first.bounding_box()
        acts = pg.locator(".space-head-actions").bounding_box()
        votes = pg.locator(".space-head .vote-line").bounding_box()
        assert loc["y"] < acts["y"] < votes["y"], (loc, acts, votes)
        expect(pg.locator(".photo-credit")).to_contain_text("Provided by:")
        expect(pg.locator(".tabs .tab-num")).to_have_count(0)                     # round 44: tabs aren't numbered
        expect(pg.locator(".space-head .contest-box")).to_contain_text("View brief")
        expect(pg.locator(".consensus-meter")).to_contain_text("Based on 48 people’s ratings")
        pg.goto(BASE + "/space/s9")
        expect(pg.locator(".consensus-meter")).to_have_count(0)               # under 10 ratings
        pg.goto(BASE + "/space/s2")
        # experiences: synthesis cards with Redesign need, observations with a rating, answers folded
        expect(pg.locator(".synth-card dt")).to_have_count(6)
        expect(pg.locator(".synth-key dt")).to_contain_text("Redesign need")
        ob = pg.locator("li.observation").first
        expect(ob.locator(".avatar")).to_be_visible()
        expect(ob.locator(".obs-text")).to_be_visible()
        expect(pg.locator("li.observation .obs-answers").first).to_be_visible()   # round 44: always shown, no accordion
        expect(pg.locator(".obs-answers summary")).to_have_count(0)
        # Base Library: material log
        pg.get_by_role("tab", name=re.compile("^Base Library")).click()
        expect(pg.locator(".material-log dt", has_text="Materials")).to_be_visible()
        # the amphitheatre's description comes from Wikipedia, credited
        pg.goto(BASE + "/browse")
        pg.get_by_label("Search").fill("Amphitheatre")
        amph = pg.locator("main a.card-record", has_text="Amphitheatre, Jawahar Kala Kendra")
        if amph.count():
            expect(amph.first.locator(".record-desc")).to_contain_text("From Wikipedia")
        # winner banner can be dismissed
        if pg.locator(".winner-banner").count():
            pg.locator(".winner-banner").get_by_role("button", name="Dismiss").click()
            expect(pg.locator(".winner-banner")).to_have_count(0)
        # sandbox: every component, with a theme picker
        pg.goto(BASE.replace("#", "") + "sandbox.html")
        expect(pg.get_by_role("heading", name="All components")).to_be_visible()
        for name in ["Buttons", "Badges", "Map card (New)", "Record card (New default space card)", "Contest box (New)", "Votes and overall consensus (New)", "Synthesis cards (New)", "Field observation (New)", "Competition card (New)", "Material log (New)", "Winner banner (New)"]:
            expect(pg.locator(".sb-item h3", has_text=name).first).to_be_visible()
        expect(pg.locator(".sb-item .consensus-meter")).to_have_count(2)    # round 44: the amphitheatre has 10+ ratings, plus the sample
        pg.locator(".sb-theme select").select_option("monograph")
        assert pg.evaluate("document.documentElement.dataset.theme") == "monograph"
        pg.locator(".sb-theme select").select_option("grayscale")
        pg.goto(BASE + "/")
        step("round 40: map card, numbered steps, record cards, type chips, header order, synthesis, observations, material log, sandbox catalogue")

        # round 41: reSPACE name, more room in the nav and tabs, consensus once the walkthrough space is approved
        expect(pg.locator(".header .brand")).to_have_text("reSPACE")
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.goto(BASE + "/space/s2")
        links = pg.locator(".nav a")
        a0, a1 = links.nth(0).bounding_box(), links.nth(1).bounding_box()
        assert a1["x"] - (a0["x"] + a0["width"]) >= 20, (a0, a1)          # nav links 1.5rem apart
        t0, t1 = pg.locator(".tabs .tab").nth(0).bounding_box(), pg.locator(".tabs .tab").nth(1).bounding_box()
        assert t1["x"] - (t0["x"] + t0["width"]) >= 0, (t0, t1)                 # round 46: Stitch tabs sit side by side,
        assert float(pg.locator(".tabs .tab").first.evaluate("e => parseFloat(getComputedStyle(e).paddingLeft)")) >= 16   # spaced by padding
        assert pg.locator(".header").bounding_box()["height"] < 80
        pg.set_viewport_size({"width": 960, "height": 800})
        pg.goto(BASE + "/")
        open_wt()
        wt = pg.locator(".demo-drawer")
        wt.get_by_role("button", name=re.compile("^(Start the walkthrough|Start again)$")).first.click()
        wt.locator(".wt-step").nth(2).locator(".wt-jump").click()        # just after the moderator approves
        wt.get_by_role("tab", name="Pages").click()
        wt.get_by_role("button", name="Close", exact=True).click()
        pg.get_by_label("Search for a space").fill("Amphitheatre, Jawahar")
        pg.locator(".map-search .result-btn").first.click()
        pg.locator(".map-card").click()
        expect(pg.locator(".consensus-meter")).to_contain_text(re.compile(r"Based on 1\d people’s ratings"))
        expect(pg.locator(".space-head .vote-line")).to_contain_text(re.compile(r"\d+% want an upgrade"))
        expect(pg.locator(".winner-banner")).to_have_count(0)   # no winner yet, no banner
        pg.set_viewport_size({"width": 1280, "height": 900})
        step("reSPACE; nav and tab spacing; 10+ residents rate the walkthrough space on approval, so consensus shows")

        # round 42: moderator level, one redesign per space version, permission types, paid tier, diagram points
        role("Architect")
        pg.goto(BASE + "/space/s4?tab=redesigns")
        pg.locator(".tabpanel").get_by_role("link", name="Upload redesign").click()
        pg.get_by_label("Title").fill("Shade sail over the steps")
        pg.get_by_label("Description").fill("A tensile shade sail on two posts so the steps stay usable at noon.")
        pg.get_by_role("button", name=re.compile("Add sample file")).last.click()
        pg.get_by_role("button", name="Continue").click()
        pg.locator(".chip", has_text="Metric").click()
        pg.get_by_role("checkbox", name="I have read and agree to these terms").check()
        pg.get_by_role("button", name="Continue").click()
        expect(pg.get_by_role("heading", name="Permissions and price")).to_be_visible()
        lic = pg.get_by_role("checkbox", name=re.compile("^Use \+ adapt licence"))
        full = pg.get_by_role("checkbox", name=re.compile("^Full design rights"))
        expect(lic).to_be_checked(); expect(full).to_be_checked()
        expect(full).to_have_accessible_name(re.compile(r"\$X,XXX"))        # each type has its fixed price
        lic.uncheck(); full.uncheck()
        pg.get_by_role("button", name="Publish").click()
        expect(pg.get_by_text("Offer at least one permission type.")).to_be_visible()
        lic.check()
        pg.get_by_role("button", name="Publish").click()
        expect(pg.locator(".banner .notice-title", has_text="Redesign published")).to_be_visible()
        pg.goto(BASE + "/space/s4/upload-redesign")                          # one redesign per space version
        expect(pg.get_by_role("heading", name="You already have a redesign for this space")).to_be_visible()
        pg.goto(BASE + "/space/s4?tab=redesigns")
        expect(pg.locator(".tabpanel").get_by_role("button", name="Edit redesign")).to_be_visible()
        role("Community member")
        pg.goto(BASE + "/space/s4?tab=redesigns")
        pg.locator(".tabpanel a", has_text="Shade sail over the steps").first.click()
        expect(pg.get_by_text("The architect offers only this permission type.")).to_be_visible()
        expect(pg.get_by_role("radio", name=re.compile("^Full design rights"))).to_have_count(0)
        expect(pg.locator("aside .display")).to_have_text("$XX")
        pg.goto(BASE + "/item/r1")                                             # older redesigns offer both
        expect(pg.get_by_role("radio", name=re.compile("^Full design rights"))).to_have_count(1)
        pg.goto(BASE + "/points?upgrade=1")
        expect(pg.get_by_text("The paid tier is paid in money only.")).to_be_visible()
        expect(pg.get_by_text("renew with points")).to_have_count(0)
        role("Paid account / co-host")                                         # hasn't posted on s7 yet
        pg.goto(BASE + "/space/s7")
        pg.locator(".space-head").get_by_role("button", name="Add your experience").click()
        dlg = pg.get_by_role("dialog", name="Add your experience")
        dlg.get_by_role("button", name="I’m not there: continue").click()
        dlg.get_by_role("button", name="Continue").click()
        dlg.get_by_label("Comments").fill("The steps are a shortcut to the market.")
        expect(dlg.get_by_text("Spatial diagram or 3D model (optional)")).to_be_visible()
        expect(dlg.get_by_text("Drawings (optional)")).to_have_count(0)
        expect(dlg.get_by_text("earns +2 extra points")).to_be_visible()
        dlg.get_by_role("button", name=re.compile("Add sample file")).first.click()
        dlg.get_by_role("button", name="Continue").click()
        dlg.locator(".chip", has_text="Busy").click()
        dlg.locator(".chip", has_text="Too hot").click()
        dlg.locator(".chip", has_text="Some difficulty").click()
        dlg.get_by_role("button", name="Continue").click()
        dlg.get_by_role("radio", name="Shade", exact=True).check(force=True)
        dlg.get_by_role("button", name="Continue").click()
        dlg.locator(".scale-step", has_text="3").click()
        dlg.get_by_role("button", name="Post experience").click()
        expect(dlg).to_have_count(0)
        expect(pg.locator("li.observation dt", has_text="Spatial diagram or 3D model").first).to_be_attached()
        pg.goto(BASE + "/points")
        hist = pg.locator("li", has_text="Spatial diagram or 3D model: ")
        expect(hist).to_contain_text("+2")                                       # extra points, always full
        step("round 42: moderator level, one redesign per version, permission types, money-only paid tier, diagram points")

        # round 43: type system in the sandbox, measured live per theme
        pg.goto(BASE.replace("#", "") + "sandbox.html")
        ts = pg.locator(".sb-item", has=pg.locator("h3", has_text="Type system"))
        expect(ts.locator(".type-table tbody tr")).to_have_count(18)
        expect(ts.locator(".type-scale li")).to_have_count(7)
        expect(ts.locator("tr[data-style='body'] td").nth(2)).to_contain_text("16px")     # body measured outside the table's small text
        expect(ts.locator("tr[data-style='h1'] td").nth(2)).to_contain_text("32px")
        expect(ts.locator(".type-family")).to_have_count(2)                                 # grayscale: system font + JetBrains Mono for tabs and buttons (round 46)
        pg.locator(".sb-theme select").select_option("monograph")
        expect(ts.locator(".type-family")).to_have_count(3)
        expect(ts.locator(".type-family", has_text="JetBrains Mono")).to_contain_text("Tab")
        expect(ts.locator("tr[data-style='h1'] td").nth(1)).to_have_text("Space Grotesk")
        expect(ts.locator("tr[data-style='badge'] td").nth(5)).to_contain_text("uppercase")
        pg.locator(".sb-theme select").select_option("grayscale")
        pg.goto(BASE + "/")
        step("round 43: type system in the sandbox: typefaces, size scale, 18 text styles, values follow the theme")

        # round 44: Sam's sandbox, map, about and review notes
        pg.goto(BASE.replace("#", "") + "sandbox.html")
        btns = pg.locator(".sb-item", has=pg.locator("h3", has_text="Buttons"))
        loc_btn = btns.get_by_role("button", name="Use my location")
        expect(loc_btn).to_have_text("")                                            # icon only
        badge_h = pg.locator(".sb-item .badge").first.bounding_box()["height"]
        chip_h = pg.locator(".chips .chip span").first.bounding_box()["height"]
        seg_h = pg.locator(".segment span").first.bounding_box()["height"]
        assert badge_h < chip_h < 40 and badge_h < seg_h < 40, (badge_h, chip_h, seg_h)
        ch = pg.locator(".sb-item", has=pg.locator("h3", has_text="Form fields")).locator("label.choice").first
        r, t = ch.locator("input").bounding_box(), ch.locator("span.stack-sm > span").first.bounding_box()
        assert abs((r["y"] + r["height"] / 2) - (t["y"] + t["height"] / 2)) <= 2, (r, t)   # radio centred on the label's first line
        tabs_item = pg.locator(".sb-item", has=pg.locator("h3", has_text=re.compile("^Tabs")))
        expect(tabs_item.locator(".tab-num")).to_have_count(0)
        expect(tabs_item.get_by_role("tab", name=re.compile("Connected spaces"))).to_have_count(0)
        ban = pg.locator(".sb-item", has=pg.locator("h3", has_text=re.compile("^Confirmation banner$")))
        expect(ban.locator(".banner .banner-link")).to_have_text("View portfolio →")
        expect(ban.get_by_role("button", name="Dismiss")).to_have_text("")          # × only
        expect(pg.locator(".sb-item .record-link")).to_have_count(0)
        expect(pg.locator(".sb-item .map-card")).not_to_contain_text("View record")
        cards = pg.locator(".sb-item", has=pg.locator("h3", has_text="Record card")).locator("a.card-record")
        tops = [c.locator(".record-kicker").bounding_box()["y"] - c.bounding_box()["y"] for c in cards.all()]
        assert max(tops) - min(tops) < 1, tops                                       # badges don't push the header down
        box = pg.locator(".sb-item .contest-box")
        expect(box).not_to_contain_text("placeholder org")
        assert box.locator("a.bold").evaluate("e => getComputedStyle(e).textDecorationLine") == "none"
        expect(pg.locator(".sb-item .obs-answers").first).to_be_visible()
        expect(pg.locator(".sb-item .obs-answers summary")).to_have_count(0)
        expect(pg.locator("article.sb-variant", has_text="Who and when, above what it pays").locator(".contest-pairs > div")).to_have_count(3)
        expect(pg.locator("article.sb-variant", has_text="Big figures, then a sentence").locator(".contest-figures")).to_be_visible()
        hw = pg.locator(".sb-item", has=pg.locator("h3", has_text="How a space gets better")).locator(".steps-row li")
        ps = [hw.nth(i).locator("p").first.bounding_box()["y"] for i in range(hw.count())]
        assert max(ps) - min(ps) < 1, ps                                             # two-line titles don't push text down
        assert pg.locator(".header .brand").evaluate("e => getComputedStyle(e).borderTopStyle") == "none"
        # landing intro: third spaces; private owner label gone
        pg.goto(BASE + "/about")
        dt = pg.locator(".dl-who dt").first.bounding_box()
        assert dt["width"] >= 180, dt
        role("Private owner")
        expect(pg.get_by_text("Private owner (no account)")).to_have_count(0)
        # a space with nothing connected has no Connected spaces tab; s2's competition card follows the choice
        role("Community member")
        pg.goto(BASE + "/space/s9")
        expect(pg.get_by_role("tab", name=re.compile("^Connected spaces"))).to_have_count(0)
        pg.goto(BASE + "/")
        step("round 44: icon button, shorter chips, aligned radios, plain tabs, banner ×, no View record, % upgrade, contest layouts, answers open, about, owner")

        # round 45: Stitch component library in the sandbox, and the conflicts side by side
        pg.goto(BASE.replace("#", "") + "sandbox.html")
        st = pg.locator("section[data-screen-label='Stitch library']")
        expect(st.get_by_role("heading", name="From the Stitch library (New)")).to_be_visible()
        expect(st.get_by_role("button", name="Submitting…")).to_be_disabled()            # loading
        expect(st.get_by_role("button", name="Submitting…")).to_have_attribute("aria-busy", "true")
        expect(st.locator(".state-field.is-error [role=alert]")).to_contain_text("Enter latitude and longitude")
        stepper = st.get_by_role("textbox", name=re.compile("^Surface area"))
        st.get_by_role("button", name="Increase Surface area").click()
        expect(stepper).to_have_value("1,249.00")
        stepper.press("ArrowDown")
        expect(stepper).to_have_value("1,248.50")
        sw = st.get_by_role("switch", name="Contour lines")
        expect(sw).to_have_attribute("aria-checked", "false"); sw.click(); expect(sw).to_have_attribute("aria-checked", "true")
        expect(st.get_by_role("switch", name="Developer tools")).to_be_disabled()
        assert st.get_by_role("checkbox", name=re.compile("Heritage buffer zones")).evaluate("e => e.indeterminate")
        cb = st.get_by_role("combobox", name="Type of space")
        cb.click(); cb.fill("chow")
        expect(st.get_by_role("option")).to_have_count(1)
        cb.press("Enter")
        expect(cb).to_have_value("Chowk (enclosed yard)")
        tags = st.get_by_label("Filter by type")
        tags.fill("Ghat"); tags.press("Enter")
        expect(st.locator(".tag", has_text="Ghat")).to_be_visible()
        st.get_by_role("button", name="Remove Colonnade").click()
        expect(st.locator(".tag", has_text="Colonnade")).to_have_count(0)
        expect(st.get_by_role("progressbar", name=re.compile("Uploading"))).to_have_attribute("aria-valuenow", "68")
        st.get_by_role("button", name="Remove site-notes.pdf").click()
        expect(st.locator(".file-queue-item")).to_have_count(2)
        expect(st.locator(".notice")).to_have_count(5)                                     # 4 kinds + the upload error
        expect(st.locator(".notice-error[role=alert]")).to_have_count(2)
        st.get_by_role("button", name="Open confirmation").click()
        dlg = pg.get_by_role("dialog", name="Announce the winner?")
        expect(dlg.locator(".summary-box")).to_contain_text("$2,500")
        dlg.get_by_role("button", name="Cancel").click()
        expect(dlg).to_have_count(0)
        pag = st.get_by_role("navigation", name="Pages")
        pag.get_by_role("button", name="Next page").click()
        expect(pag.get_by_role("button", name="2")).to_have_attribute("aria-current", "page")
        expect(pag).to_contain_text("Showing 13–24 of 216 spaces")
        expect(st.locator(".badge .badge-dot")).to_have_count(2)
        cf = pg.locator("section[data-screen-label='Stitch decisions']")
        expect(cf.locator("article.sb-item")).to_have_count(5)
        for h in ["1. Tabs: Stitch, without numbers", "2. Button labels: Stitch", "3. Field labels: kept ours", "4. Confirmation banner: Stitch", "5. Wording: in between, sentence case"]:
            expect(cf.get_by_role("heading", name=h)).to_be_visible()
        expect(cf.locator(".cmp-col")).to_have_count(10)
        pg.goto(BASE + "/")
        step("round 45: Stitch components in the sandbox (buttons, fields, switches, combobox, tags, uploads, alerts, dialogs, pagination) and 5 conflicts side by side")

        # round 46: Sam's picks from the Stitch library
        pg.goto(BASE.replace("#", "") + "sandbox.html")
        st = pg.locator("section[data-screen-label='Stitch library']")
        expect(st.get_by_role("search")).to_have_count(0)                                  # no search-with-a-button
        btn = pg.locator(".sb-item .btn-primary").first
        assert btn.evaluate("e => getComputedStyle(e).textTransform") == "uppercase"
        assert "JetBrains Mono" in btn.evaluate("e => getComputedStyle(e).fontFamily")
        pg.goto(BASE + "/space/s2")
        tab = pg.locator(".tabs .tab").first
        assert tab.evaluate("e => getComputedStyle(e).textTransform") == "uppercase"
        expect(pg.locator(".tabs .tab-num")).to_have_count(0)
        assert pg.locator(".tabs .tab[aria-selected=true]").evaluate("e => getComputedStyle(e).backgroundColor") != "rgba(0, 0, 0, 0)"   # filled selected tab
        expect(pg.locator(".space-head .space-ref")).to_have_text("SP-0102")
        expect(pg.locator(".space-head .badge", has_text="Contest open").locator(".badge-dot")).to_have_count(1)
        role("Moderator")
        pg.goto(BASE + "/moderation")
        expect(pg.locator("table .space-ref").first).to_have_text(re.compile(r"^SP-\d{4}$"))
        expect(pg.locator(".badge", has_text="Pending").locator(".badge-dot")).to_have_count(0)   # no pending badge in the table itself
        pg.goto(BASE + "/space/s9")
        expect(pg.locator(".space-head .badge", has_text="Pending").locator(".badge-dot")).to_have_count(1)
        role("Community member")
        pg.goto(BASE + "/profile")
        expect(pg.get_by_role("button", name="Delete account")).to_have_class(re.compile("btn-danger"))
        pg.goto(BASE + "/")
        step("round 46: Stitch tabs (no numbers) and button labels everywhere, success alert as banner, danger buttons, dot badges, space references, wording")

        # round 47: Sam's landing notes
        role("Architect")
        pg.goto(BASE + "/")
        expect(pg.locator(".approvals-chip")).to_have_count(0)
        cnt = pg.locator(".count-badge")
        expect(cnt).to_be_visible()
        assert cnt.evaluate("e => parseFloat(getComputedStyle(e).borderTopLeftRadius)") <= 2       # small square
        q, loc = pg.locator("#map-q").bounding_box(), pg.get_by_role("button", name="Use my location").bounding_box()
        assert abs(q["y"] - loc["y"]) < 2 and loc["x"] > q["x"] + q["width"], (q, loc)          # same line, to the right
        for h in pg.locator(".steps-row h3").all():
            assert h.evaluate("e => e.scrollWidth <= e.clientWidth + 1 && e.getClientRects().length === 1"), h.text_content()
        assert pg.locator(".coop-band").evaluate("e => getComputedStyle(e).alignItems") == "center"
        expect(pg.get_by_role("link", name="See all spaces")).to_contain_text("→")
        expect(pg.locator(".leaflet-tile-pane").first).to_be_attached()                          # map tiles layer present
        step("round 47: moderator progress in the account menu, square unread count, locate beside search, one-line step titles, co-op centred, arrow links, map tiles")

        # round 48: map tiles without the CARTO watermark, Commons photos, encyclopedia-style descriptions
        pg.goto(BASE + "/")
        tiles = pg.locator(".leaflet-tile-pane img")
        expect(tiles.first).to_be_attached()
        assert all("cartocdn" not in (t.get_attribute("src") or "") for t in tiles.all())
        assert "tile.openstreetmap.org" in (tiles.first.get_attribute("src") or "")
        pg.goto(BASE + "/browse")
        expect(pg.get_by_text("Protected, slightly hidden")).to_have_count(0)                      # feelings no longer stand in for descriptions
        pg.goto(BASE + "/space/s5")
        img = pg.locator(".space-head-photo img")
        expect(img).to_have_attribute("src", re.compile(r"upload\.wikimedia\.org"))
        cap = pg.locator(".space-head-photo .photo-credit")
        expect(cap).to_contain_text("Provided by:")
        expect(cap.locator(".photo-source")).to_contain_text("Jakub Hałun")
        expect(cap.get_by_role("link", name="CC BY-SA 4.0")).to_have_attribute("href", re.compile("creativecommons.org"))
        expect(cap.get_by_role("link", name="Wikimedia Commons")).to_have_attribute("href", re.compile("commons.wikimedia.org/wiki/File:20191218_Stepwell"))
        step("round 48: OpenStreetMap tiles (Esri fallback, no CARTO), Commons photos credited with author and licence, Wikipedia-style descriptions")

        # round 49: the team's own photos and real places in the walled city
        pg.goto(BASE + "/space/s2")
        expect(pg.locator(".space-head h1")).to_have_text("Chand Pol Bazaar")
        expect(pg.locator(".space-head-photo img")).to_have_attribute("src", re.compile(r"demo/places/chandpol\.jpg$"))
        expect(pg.locator(".space-head-photo .photo-source")).to_have_count(0)                  # the team's photo, not a Commons one
        pg.goto(BASE + "/browse")
        for name in ["Jantar Mantar", "Badi Chaupar", "Govind Devji Temple", "Chandni Chowk"]:
            expect(pg.locator("main a.card", has_text=name).first.locator("img")).to_have_attribute("src", re.compile(r"demo/places/"))
        step("round 49: team photos as covers for Chand Pol Bazaar, Badi Chaupar, Jantar Mantar, Govind Devji, Jaleb Chowk, Tripolia Gate, Isarlat, Atish Market, Chandni Chowk")

        # round 50: the brief asks the shortlist for a bill of quantities, and round 2 requires one
        pg.goto(BASE + "/contest/c1")
        sub = pg.locator("section", has=pg.get_by_role("heading", name="What to submit"))
        expect(sub).to_contain_text("bill of quantities")
        expect(sub).to_contain_text("One concept sheet")
        expect(pg.locator(".rounds")).to_contain_text("with a bill of quantities")
        step("round 50: competition brief requires a bill of quantities with full proposals; judges see it")

        # round 51: "Use the Jawahar Kala Kendra photo" lives in Demo controls, not on the page
        role("Community member")
        pg.goto(BASE + "/space/new")
        expect(pg.locator("main").get_by_role("button", name=re.compile("Jawahar Kala Kendra photo"))).to_have_count(0)
        if pg.locator(".demo-drawer").count() == 0: pg.locator(".demo-pill").click()
        pg.locator("#demo-tab-pages").click()
        expect(pg.locator(".demo-page-actions")).to_have_count(0)                              # round 52: only in the Walkthrough tab
        pg.locator("#demo-tab-walkthrough").click()
        onpage = pg.locator(".demo-page-actions")
        expect(onpage.get_by_role("heading", name="On this page")).to_be_visible()
        onpage.get_by_role("button", name=re.compile("Use the Jawahar Kala Kendra photo")).click()
        expect(pg.locator(".photo-tile img")).to_have_attribute("src", re.compile("jkk-kund-steps"))
        expect(onpage.get_by_role("button", name=re.compile("Use the Jawahar Kala Kendra photo"))).to_have_count(0)   # gone once the photo is in
        expect(onpage.get_by_role("button", name=re.compile("Fill with Jawahar Kala Kendra details"))).to_be_visible()
        expect(pg.locator("main").get_by_role("button", name=re.compile("Fill with Jawahar"))).to_have_count(0)
        pg.goto(BASE + "/browse")
        expect(pg.locator(".demo-page-actions")).to_have_count(0)
        step("round 51: the Jawahar Kala Kendra photo shortcut moved from the page to Demo controls › On this page")

        # round 53: sample files on contest entries, a fill for the contest request, a redesign after fast forward
        role("Architect")
        pg.goto(BASE + "/contest/c3/enter")
        expect(pg.locator("main").get_by_role("button", name=re.compile("Add sample file"))).to_have_count(0)
        walk_action("concept sheet", close=True)
        expect(pg.locator("main .files")).to_contain_text("concept-sheet.pdf")
        role("Paid account")
        pg.goto(BASE + "/contest/request")
        walk_action("Fill the contest request", close=True)
        expect(pg.get_by_label("Brief")).not_to_have_value("")
        expect(pg.get_by_label("Total you will fund")).not_to_have_value("")
        pg.get_by_role("button", name="Send request").click()
        expect(pg.get_by_role("heading", name="Request sent")).to_be_visible()
        step("round 53: concept and proposal sample files in Demo controls › Walkthrough; Fill the contest request")

        # round 54: fill the concept from Demo controls; the On this page box is sticky
        role("Architect")
        pg.goto(BASE + "/contest/c3/enter")
        if pg.locator(".demo-drawer").count() == 0: pg.locator(".demo-pill").click()
        pg.locator("#demo-tab-walkthrough").click()
        assert pg.locator(".demo-page-actions").evaluate("b => getComputedStyle(b).position") == "sticky"
        walk_action("Fill the concept", close=True)
        expect(pg.get_by_label("Title")).not_to_have_value("")
        expect(pg.locator("main .files")).to_contain_text("concept-sheet.pdf")
        pg.locator("main").get_by_role("button", name=re.compile("submit", re.I)).last.click()
        expect(pg).to_have_url(re.compile(r"#/contest/c3$"))
        step("round 54: Fill the concept in Demo controls › Walkthrough; On this page stays in view")

        # round 56: phone layout. No sideways scroll; the nav folds behind a menu button; the drawer fills the screen
        pg.set_viewport_size({"width": 390, "height": 844})
        role("Moderator")
        for rt in ["/", "/browse", "/space/s2", "/contests", "/contest/c1", "/space/new", "/moderation", "/points", "/contest/request", "/architects"]:
            pg.goto(BASE + rt); pg.wait_for_timeout(300)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            assert sw <= 390, f"{rt} scrolls sideways on a phone ({sw}px)"
        expect(pg.locator("#main-nav")).to_be_hidden()
        pg.get_by_role("button", name="Menu").click()
        expect(pg.locator("#main-nav").get_by_role("link", name="Contests", exact=True)).to_be_visible()
        expect(pg.locator("#main-nav").get_by_role("link", name=re.compile(r"^Approvals"))).to_be_visible()
        pg.locator("#main-nav").get_by_role("link", name="Contests", exact=True).click()
        expect(pg).to_have_url(re.compile(r"#/contests$"))
        expect(pg.locator("#main-nav")).to_be_hidden()
        pg.locator(".demo-pill").click()
        assert pg.locator(".demo-drawer").evaluate("d => Math.round(d.getBoundingClientRect().width)") == 390
        pg.locator(".demo-drawer").get_by_role("button", name="Close", exact=True).click()
        pg.set_viewport_size({"width": 1280, "height": 900})
        expect(pg.get_by_role("button", name="Menu")).to_be_hidden()
        step("round 56: phone layout, menu button, full-width demo drawer")

        # round 57: map pins are teardrops with a drawing of the space's type; the type chips carry the same drawings
        pg.goto(BASE + "/browse"); pg.wait_for_timeout(600)
        pins = pg.locator(".map-pins .pin.pin-shaped")
        assert pins.count() >= 10 and pg.locator(".map-pins .pin.pin-shaped .pin-icon").count() == pins.count()
        icons = set(pg.locator(".map-pins .pin-icon").evaluate_all("els => els.map(e => e.getAttribute('d'))"))
        assert len(icons) >= 5, f"expected a different drawing per type, got {len(icons)}"
        assert pg.locator(".type-chips .chip-icon").count() >= 5
        pb = pins.first.bounding_box(); assert pb["height"] > pb["width"], "pin should be a teardrop"
        step("round 57: type pins and chip icons")

        # every route loads for every role without errors
        routes = ["/", "/browse", "/space/s1", "/space/s1?tab=library", "/space/s1?tab=diagram", "/space/new", "/item/r1", "/item/m1", "/checkout?item=r4&rights=licence",
                  "/purchase/p-seed1", "/purchases", "/portfolio", "/architect/u-a2", "/ranking", "/contests", "/contest/c1", "/contest/c2", "/contest/request",
                  "/moderation", "/moderation/s7", "/flags", "/points", "/co-op", "/notifications", "/earnings", "/profile", "/contributions", "/spaces/ranking", "/about", "/contact", "/privacy", "/contest/c3/enter", "/about", "/moderation/s8", "/space/s3?tab=model", "/space/s6?tab=archived", "/space/s2?tab=model", "/architects", "/login", "/space/s2/upload-redesign?contest=c1", "/membership", "/member/u-c2", "/contest/c4/judge", "/item/dg-s2", "/item/dg-s2-ai", "/removal/s3", "/terms", "/signup", "/nope",
                  "/space/s8/upload-redesign", "/space/s8/upload-diagram"]
        for r in ["Visitor", "Community member", "Architect", "Moderator", "Paid account", "Private owner"]:
            for rt in routes:
                pg.goto(BASE + rt)
                role(r)
                pg.wait_for_timeout(40)
                if pg.locator("main").count() == 0:
                    errors.append(f"no main on {rt} as {r}")
        step("all routes x all roles render")

        pg.set_viewport_size({"width": 390, "height": 800})
        pg.goto(BASE + "/space/s1")
        pg.screenshot(path="/home/claude/shot_mobile.png")
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.goto(BASE + "/space/s1")
        pg.screenshot(path="/home/claude/shot_space.png", full_page=True)
        pg.goto(BASE + "/")
        pg.screenshot(path="/home/claude/shot_landing.png", full_page=True)
        b.close()

try:
    run()
finally:
    print("ERRORS:", len(errors))
    for e in errors[:20]:
        print(" ", e)
