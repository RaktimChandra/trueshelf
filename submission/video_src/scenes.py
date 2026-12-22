"""Narration for the Round 2 explainer video, scene by scene (also exported as submission/VIDEO_SCRIPT.md)."""

SCENES = [
    ("title", "slide:sl-01.png", [
        "This is TrueShelf, from team vortexxx, for the Multi-Supplier Optimization track of TBO VoyageHack 4.0.",
        "TrueShelf puts every supplier's version of the same hotel, room or experience on one shelf, at its true price.",
        "Everything you will see is a working prototype, and every number is measured.",
    ]),
    ("problem", "slide:sl-02.png", [
        "TBO buys the same hotel from many suppliers, and each one names it, prices it, describes it and photographs it differently.",
        "In our supplier world, one thousand six hundred and fifty-seven supplier records describe just five hundred and seventy-four hotels.",
        "In up to sixty-five percent of rooms, the cheapest headline is not the best deal.",
        "A hotel arrives with nearly nineteen images, half of them duplicates, and a city's first sightseeing screen shows the same ticket again and again.",
    ]),
    ("pipeline", "slide:sl-03.png", [
        "TrueShelf answers four questions in order.",
        "Is this the same hotel, room or experience? What is the best content for it? What does each offer really cost? And what should an agent see first?",
        "Only uncertain cases reach a person, and supplier reliability comes from TBO's own booking outcomes.",
    ]),
    ("shelf", "app:shelf", [
        "Here is Dubai. On the left is what TrueShelf did: six hundred and forty-three supplier records became two hundred and ten hotels.",
        "Switching to the supplier feed as it arrives today, the same hotel appears several times, sorted by a headline price that hides breakfast, cancellation terms and supplier risk.",
        "Switching back, there is one card per real hotel, ranked, with a like-for-like price up front, and a warning when the cheapest headline is really the dearer deal.",
    ]),
    ("same", "app:same", [
        "Why is this one hotel?",
        "Three suppliers spell it differently, format the phone and address differently, and place it a few dozen metres apart.",
        "A calibrated model, trained only on other cities, scored every pair above ninety percent, so they merged automatically, while sister hotels a hundred metres away stay separate.",
    ]),
    ("rooms", "app:rooms", [
        "Rooms. Three suppliers named this room three different ways, with rate-plan words mixed into the names, and TrueShelf maps them to one room.",
        "Clicking this breakfast offer shows its like-for-like price: what the agent pays, minus the value of breakfast, plus the cost of its cancellation terms and of this supplier's failure rate.",
        "The offer that looks cheapest is not the best deal.",
    ]),
    ("content", "app:content", [
        "New in this round: content and images. For each hotel, TrueShelf builds one golden record from every supplier's version.",
        "Here in Bangkok, twenty-two supplier images became twelve distinct photos.",
        "This is what the suppliers actually sent: the same photo resized, cropped, recoloured and watermarked, and one photo that belongs to a different hotel.",
        "TrueShelf compares the pixels, keeps the best clean copy of each photo, and leads with the building.",
        "Amenities are decided by truth discovery, which learns which suppliers over-claim, so the gym and the beach that only BlueRoute claims for this hotel are not shown as fact.",
        "Every field keeps its source.",
    ]),
    ("sightseeing", "app:ss", [
        "Sightseeing. The same attraction is not the same product, so each product is broken into experience atoms: access, transfer, meal, guide, group and cancellation.",
        "Identical products merge across suppliers, and the city is now ranked.",
        "Compared with a raw list sorted by price, the first screen shows all five attractions instead of three, never the same product twice, and fewer bookings expected to fail.",
        "When a cheaper supplier is really the dearer deal, it says so, and missing durations are filled from suppliers selling the identical product.",
    ]),
    ("review", "app:review", [
        "The review desk. Out of more than a hundred thousand candidate hotel pairs, only thirty-nine reach a person.",
        "They are ordered by booking value at risk, each with its reasons, and every decision becomes a training label.",
    ]),
    ("ledger", "app:ledger", [
        "The supplier reliability ledger counts price jumps, confirmation failures and supplier cancellations per supplier and destination, with an interval.",
        "Thin evidence is pulled toward the city average, so fourteen lucky bookings never earn a perfect grade.",
    ]),
    ("assume", "app:assume", [
        "Every rupee and every ranking weight is configuration, not code.",
        "Move a slider, and prices and ranks update instantly, using the same engine as the server, matched to the rupee by an automated test.",
    ]),
    ("evidence", "app:evidence", [
        "The evidence screen. Hotel matching scores an F1 of zero point nine nine six on cities the model never saw, against zero point seven nine five for a name-and-distance rule.",
        "Photo de-duplication scores zero point nine nine three, and galleries drop from nearly nineteen images to nine, while keeping ninety-nine point nine percent of real photos.",
        "The honest limits are written here too.",
    ]),
    ("proof", "app:proof", [
        "Don't trust the slides: run them.",
        "The proof page re-runs our held-out evaluation in your own browser, and links the code, the prototype and all sixty-four tests, which run on every push.",
    ]),
    ("close", "slide:sl-10.png", [
        "Every line of the brief is built and measured.",
        "Next, we would like to prove it on TBO's own data: shadow mode on one city, calibration with real bookings, then an A/B test on conversion, cancellations and failed confirmations.",
        "Thank you.",
    ]),
]
