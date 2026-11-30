// Permission types for a redesign (Nov 30). The architect picks which types a redesign
// offers when uploading it; each type has one fixed platform price; the buyer picks one.
export const RIGHTS = [
  { id: 'licence', title: 'Use + adapt licence', text: 'Use the files and adapt them for your own project. You cannot redistribute them.', price: (cfg) => cfg.priceLabel },
  { id: 'full', title: 'Full design rights (agencies)', text: 'The right to build this design and adapt it for construction. The architect keeps copyright and must be credited.', price: (cfg) => cfg.fullRightsLabel },
];
export const rightById = (id) => RIGHTS.find((r) => r.id === id) || RIGHTS[0];
// Redesigns made before permission types existed offer both.
export const offeredRights = (redesign) => RIGHTS.filter((r) => (redesign?.rights || ['licence', 'full']).includes(r.id));
