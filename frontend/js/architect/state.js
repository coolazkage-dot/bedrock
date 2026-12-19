// The one place the Architect studio keeps its mutable state.
// Other modules import `state` and read or write its fields.
export const state = {
  brief: null, // parsed requirements for the whole studio (see brief-parser.js)
  designs: [], // the three concepts: { concept, brief, roof }
  current: 0, // index of the selected concept
  floor: 0, // 0 = ground floor, 1 = upper floor (2D plan and floor buttons)
  viewMode: "3d", // "3d" or "2d"
  cutaway: false, // interior cutaway in the 3D view
  pickedTown: null, // town chosen by the user on the map or list (beats the brief text)
  plotArea: null, // m², set when a plot is sent over from the Land tab
};

export const currentDesign = () => state.designs[state.current];
