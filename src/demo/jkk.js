// Jawahar Kala Kendra walkthrough (round 23): the real photo, diagram and details used
// when the kund is documented live during the demo. See DemoContext JKK_* actions and
// the Walkthrough section of Demo controls.
export const JKK_NAME = 'Amphitheatre, Jawahar Kala Kendra';
// The kund itself (not other spaces there, like the gallery s17). In the walkthrough the
// space documented live is flagged `jkk` when it's created, so it's found whatever it's
// named (round 28: a different name used to leave step 1 unticked).
export const isJkk = (space) => !!space && (!!space.jkk || /^(Amphitheatre|Kund)\b.*Jawahar Kala Kendra/i.test(space.name || ''));

// Where the photo was taken: the centre of the kund (OpenStreetMap outline, way 1146531080).
// Round 40: the description on cards and the map card. Two lead sentences from the
// English Wikipedia article (CC BY-SA 4.0), shown with a "From Wikipedia" link. The
// amphitheatre has no article of its own, so this describes the arts centre it sits in.
export const JKK_WIKI = {
  text: 'The Jawahar Kala Kendra (JKK) is a multi-arts center located in the city of Jaipur, India. It adapts and applies concepts from ancient architectural principles called the Vastu Vidya.',
  title: 'Jawahar Kala Kendra',
  url: 'https://en.wikipedia.org/wiki/Jawahar_Kala_Kendra',
};

export const JKK_POINT = { lat: 26.87632, lng: 75.80914, label: 'at Jawahar Kala Kendra, JLN Marg' };
// About 31 m square: a third of the ~94 m main square of Correa's nine-square plan.
export const JKK_SHAPE = { mode: 'rect', pts: [{ x: -15.5, y: 15.5 }, { x: 15.5, y: 15.5 }, { x: 15.5, y: -15.5 }, { x: -15.5, y: -15.5 }], r: 17 };

export const JKK_PHOTO = {
  id: 'jkk-photo',
  src: 'demo/jkk-kund-steps.jpg',
  alt: 'A person reading on the red sandstone steps of the amphitheatre at Jawahar Kala Kendra, with the high sandstone wall behind',
};
export const JKK_DIAGRAM_FILE = 'jkk-axonometric-and-plan.png';
export const JKK_DIAGRAM = {
  src: 'demo/jkk-spatial-diagram.png',
  label: 'Axonometric of the amphitheatre over the nine-square plan',
  alt: 'Exploded axonometric drawing: the stepped central square of Jawahar Kala Kendra lifted above the full nine-square plan, with the pivoted entrance square at the bottom',
};

// What "Fill with Jawahar Kala Kendra details" puts in the questionnaire.
export const JKK_FIELDS = {
  name: JKK_NAME,
  type: 'courtyard',
  feelings: 'Calm and open between events; full and loud at festivals. Enclosed on all sides by the 8 m walls of the squares around it.',
  transition: 'From the shaded galleries of the surrounding squares you step out into the open-to-sky centre and down its stepped platforms.',
  materiality: ['Sandstone', 'Marble'],
  sensory: 'Glare and heat off the sandstone at midday; sound carries between the high walls',
  activity: 'Performances, festivals and craft fairs; between events people sit on the steps to read or wait',
  materials: 'Open to the sky with little shade. Designed by Charles Correa for the Government of Rajasthan, 1986–92',
};

// Experiences from other members (the "lots of votes" step).
// Round 29: Sam's own photos of Jawahar Kala Kendra (public/demo/jkk/, resized, location
// data removed), attached to the other members' experiences. They only appear once the
// kund exists: with its seeded experiences, or in the walkthrough when the community
// step adds them.
const P = (file, alt) => ({ src: `demo/jkk/${file}.jpg`, alt });
export const JKK_EXPERIENCE_PHOTOS = {
  'u-c2': [
    P('open-square-lawn', 'The open square at dusk: tiers of red sandstone steps on three sides, a lawn with a round patterned stone platform in the middle, people sitting on the steps'),
    P('lane-to-court', 'A narrow lane between tall red walls opening onto a sunlit court where people sit on the ground'),
    P('wall-at-sunset', 'The top of a red sandstone wall against a sunset sky, trees beyond'),
  ],
  'u-c3': [
    P('stair-court-shade', 'A narrow court with a stair along one wall, two people standing in the strip of shade at midday'),
    P('stepped-walls', 'Stepped stair forms climbing the red walls of a court against a pale sky'),
    P('stepped-parapet-window-grid', 'Stepped parapets and a small grid of square windows, a tall red pier in front'),
    P('pier-round-box', 'A tall red pier with a round box projecting from it against the sky'),
    P('wall-edge-sky', 'The edge of a high red wall cutting across the sky over a lower block'),
    P('court-jaali-window', 'A small red court with a stone jaali window and a low step'),
  ],
  'u-a2': [
    P('court-from-above', 'Looking down into a court: stepped walls, a sunken opening and an external stair, the city and hills beyond'),
    P('stair-beside-tower', 'An external stair rising beside a tall tower, louvred windows in the wall'),
    P('zigzag-stairs', 'Stairs zigzagging up the walls of a small court'),
    P('tower-round-projection', 'Looking up at a tower with a round projection, between two red walls'),
    P('enclosed-court-doorway', 'An enclosed court with a doorway, small windows and a raised stone step'),
    P('outer-wall-balcony', 'The outer sandstone wall with a projecting balcony box, a bare tree beside it'),
    P('path-along-outer-wall', 'A stone-paved path along the tall outer wall, planting on the other side'),
    P('gap-between-walls', 'Two tall red walls frame a gap, with steps up to a white building beyond'),
  ],
};

// Round 32: the gallery next to the kund (s17) shows this one.
export const JKK_GALLERY_PHOTO = P('passage-into-court', 'A paved passage opening into a courtyard, with a wooden door and small windows');

export const JKK_COMMUNITY = [
  { userId: 'u-c2', onSite: true, text: 'Came for an evening performance. Every step was taken and people stood along the top edge.', answers: { use: 'Became a gathering spot', feel: ['Busy', 'Welcoming'], senses: ['Noisy'], access: 'Some difficulty', fix: 'Shade', need: 7, why: ['Underutilized'] } },
  { userId: 'u-c3', onSite: true, text: 'At midday it is empty and the stone is too hot to sit on. It needs shade if it is going to be used outside events.', answers: { use: 'Just passed through', feel: ['Exposed'], senses: ['Too hot'], access: 'Easy', fix: 'Shade', need: 8, why: ['Unused'] } },
  { userId: 'u-a2', onSite: true, text: 'During Lokrang the steps fill completely. With that many people the 8 m walls trap the heat and sound; most of the year it sits empty.', answers: { use: 'Became a gathering spot', feel: ['Busy'], senses: ['Noisy', 'Too hot'], access: 'Some difficulty', fix: 'Shade', need: 6, why: ['Underutilized'] } },
];
export const JKK_EXTRA_VOTES = 16; // other members' votes, so the space ranks high (round 41: 24 less the residents' 8)

// Round 41: once the amphitheatre is approved in the walkthrough, ten residents rate it,
// so the space has 10+ responses and shows its overall consensus. Short, no photos.
export const JKK_RESIDENTS = [
  { need: 8, onSite: true, why: ['Unused'], use: 'Just passed through', text: 'Empty at noon every day I walk past. Shade would change that.' },
  { need: 7, onSite: true, why: ['Underutilized'], use: 'People stop a while', text: 'Good for sitting in the evening, but there is nowhere to sit in the shade.' },
  { need: 9, onSite: true, why: ['Unsafe'], use: 'Just passed through', text: 'The steps have no handrail. My mother cannot get down to the bottom.' },
  { need: 6, onSite: false, why: ['Underutilized'], use: 'Became a gathering spot', text: 'We come for Lokrang. Outside the festival it is hardly used.' },
  { need: 4, onSite: true, use: 'Became a gathering spot', text: 'It works well as it is for performances. Please do not change the steps.' },
  { need: 8, onSite: true, why: ['Unused', 'Underutilized'], use: 'Just passed through', text: 'Too hot to use from March to June. A light canopy would help.' },
  { need: 7, onSite: true, why: ['Underutilized'], use: 'People stop a while', text: 'Students sketch here in the morning. Water and shade would make it a whole-day place.' },
  { need: 5, onSite: false, use: 'People stop a while', text: 'Beautiful space. Maybe just better lighting for evening events.' },
  { need: 9, onSite: true, why: ['Unsafe'], use: 'Just passed through', text: 'After dark the lower steps are hard to see. Someone slipped last winter.' },
  { need: 6, onSite: true, why: ['Underutilized'], use: 'Became a gathering spot', text: 'Families sit on the top steps on Sundays. The bottom is always empty.' },
];

// The contest the local authority hosts.
export const JKK_CONTEST = {
  brief: 'Make the amphitheatre usable every day, not only during festivals: shade, air movement and seating that keep the stepped amphitheatre and Correa’s open-to-sky centre intact.',
  budget: '6000',
  shortlistPay: '400',
  criteria: 'Keeps the open-to-sky centre and the steps\nShade and cooling that work at midday in May\nBuildable within the budget',
};
// Concepts from other architects, so the host has something to shortlist.
export const JKK_ENTRIES = [
  { architectId: 'u-a2', title: 'Shade sails on the top edge', summary: 'Four tensioned sails rigged from the 8 m walls, raised for festivals and lowered at midday.' },
  { architectId: 'u-a3', title: 'A cooling channel in the lowest step', summary: 'A shallow water channel around the bottom tier, fed by rainwater stored under the stage.' },
];
