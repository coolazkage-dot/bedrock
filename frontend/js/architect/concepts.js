// The three design concepts offered for every brief.
import { linearLayout, stackedLayout, wingLayout } from "./layouts.js";

export const CONCEPTS = [
  {
    id: "A",
    name: "Linear Pavilion",
    tag: "Single storey, flat roof, long glazed frontage",
    layout: linearLayout,
    roof: "flat",
    wall: 0xe9e6df,
    why: "Bedrooms sit in one quiet wing at the back; living and garage face the street. Wide eaves-free flat roof suits a contemporary look and easy solar mounting.",
    advantages: [
      "Everything on one level, so it is simple to build and accessible",
      "Cross-ventilation through every bedroom",
      "Flat roof is easy to fit with solar",
    ],
    tradeoffs: ["Largest footprint and plot needed", "Flat roofs need good waterproofing detail"],
  },
  {
    id: "B",
    name: "Stacked House",
    tag: "Two storeys, mono-pitch roof, compact footprint",
    layout: stackedLayout,
    roof: "mono",
    wall: 0xd8dcde,
    why: "Living and garage on the ground floor, all bedrooms upstairs. A compact 12 × 9 m footprint keeps the foundation and roof small.",
    advantages: [
      "Smallest footprint, so it fits narrower plots",
      "Private upstairs bedroom floor",
      "Balcony possible over the entrance",
    ],
    tradeoffs: ["Stairs and a second slab add cost", "Bedrooms not step-free"],
  },
  {
    id: "C",
    name: "Wing House",
    tag: "Single storey, gable roof, bedroom wing and veranda",
    layout: wingLayout,
    roof: "gable",
    wall: 0xe6dccb,
    why: "A bedroom wing is separated from the open living zone, with a covered veranda facing the garden. The pitched roof sheds rain well.",
    advantages: [
      "Clear split between quiet and social zones",
      "Pitched roof sheds rain and gives roof space for insulation",
      "Veranda shades the front",
    ],
    tradeoffs: ["Longer plumbing runs", "Gable roof is harder to cover fully with solar"],
  },
];
