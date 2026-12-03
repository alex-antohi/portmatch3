// Short public labels for ports, keyed by market and port id.
// docs/DATA_API.md ("Known label issue") allows this map until the pack has a product-side label.
// A port that is not in the map shows its label_ro from the file.
const LABELS = {
  craft: {
    hole_mm: "diametrul găurii",
    inner_diameter_mm: "diametrul interior",
    attach_id_mm: "orificiul de prindere al închizătorii",
    thickness_mm: "grosimea firului", // roles: wire, cord, thread
    ring_wire_mm: "grosimea sârmei inelului", // label_product_ro is null and label_ro is "ring wire mm" (roles: jump_ring)
  },
};

// Order: the file's neutral label (label_product_ro, announced by the lead), then this map, then label_ro.
export const portLabel = (market, port) => port.label_product_ro ?? LABELS[market]?.[port.id] ?? port.label_ro;
