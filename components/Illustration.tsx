// Original vector artwork for the planner and three sample briefs.
export function Glyph({ n }: { n: number }) {
  return (
    <svg width="66" height="66" viewBox="0 0 72 72" aria-hidden>
      {n === 0 ? (
        <g transform="rotate(15 36 36)">
          <circle cx="49" cy="24" r="13" fill="#ffb943" />
          <g stroke="#efa82e" strokeWidth="2" strokeLinecap="round">
            <path d="M49 5V1m16 23h5M60 12l4-4m-4 28 4 4" />
          </g>
          <path
            d="M16 10h29l-4 42H21Z"
            fill="#fff4ce"
            stroke="#7f5822"
            strokeWidth="1.6"
          />
          <path d="M18 22h26l-2 23H20Z" fill="#ffce62" />
          <path
            d="M21 52h20v8q0 3-3 3H24q-3 0-3-3Z"
            fill="#f89635"
            stroke="#7f5822"
            strokeWidth="1.6"
          />
          <path d="M18 14h25m-20 43h16" stroke="#7f5822" />
          <circle cx="31" cy="32" r="6" fill="#fff4ce" />
          <path d="M27 41h8" stroke="#8b4c10" strokeWidth="2" />
        </g>
      ) : n === 1 ? (
        <g transform="rotate(-15 36 36)" stroke="#294d50" strokeWidth="2">
          <path
            d="M10 40v-6a26 26 0 0152 0v6h-6v-6a20 20 0 00-40 0v6Z"
            fill="#effdf7"
          />
          <path
            d="M11 34H8q-4 0-4 6v8q0 8 8 8h48q8 0 8-8v-8q0-6-6-6h-4"
            fill="#5caf9b"
            stroke="none"
          />
          <path fill="#dff6e7" stroke="none" d="M16 34h40v27H16z" />
          {[12, 46].map((x) => (
            <g key={x}>
              <rect x={x} y="29" width="14" height="32" rx="6" fill="#278374" />
              <path
                d={`M${x + 9} 34v21`}
                stroke="#8fddbb"
                strokeWidth="3"
                strokeLinecap="round"
              />
            </g>
          ))}
        </g>
      ) : (
        <g
          transform="rotate(-12 36 36)"
          stroke="#474369"
          strokeWidth="2"
          strokeLinejoin="round"
        >
          <path
            d="M24 19h24q12 0 15 16l4 16q1 16-12 10L44 50H28L17 61Q4 67 5 51l4-16q3-16 15-16Z"
            fill="#9c94ea"
          />
          <path
            d="M24 15h24q12 0 15 16l3 17q2 14-10 9L44 46H28L16 57Q4 62 6 48l3-17q3-16 15-16Z"
            fill="#e1deff"
          />
          <path d="M19 23h6v6h6v6h-6v6h-6v-6h-6v-6h6Z" fill="#7069bb" />
          <circle cx="47" cy="35" r="4" fill="#ffaf66" />
          <circle cx="55" cy="28" r="4" fill="#8883e7" />
        </g>
      )}
    </svg>
  );
}
export function BrandArt() {
  return (
    <svg
      className="heroart"
      width="258"
      height="106"
      viewBox="0 0 258 106"
      fill="none"
      aria-hidden
    >
      <path
        d="M8 71C29 83 57 75 65 60C75 41 50 42 55 59C60 77 112 86 143 67C171 50 196 34 248 45"
        stroke="#87a899"
        strokeWidth="1.6"
        strokeDasharray="4 5"
        strokeLinecap="round"
      />
      <g stroke="#173d35" strokeWidth="2.2" strokeLinejoin="round">
        <path d="M74 60L127 37L185 61V69L131 96L74 69Z" fill="#258570" />
        <path d="M74 60L127 36L185 61L131 87Z" fill="#c3efd5" />
        <path d="M74 48L127 24L185 49V56L131 83L74 56Z" fill="#90cbac" />
        <path d="M74 48L127 24L185 49L131 75Z" fill="#fbfff6" />
        <path d="M131 75V83m0 5v8" />
        {[
          [103, 45, 12],
          [122, 53, 25],
          [141, 43, 32],
        ].map(([x, y, h], i) => (
          <g key={x} transform={`translate(${x} ${y})`}>
            <path
              d={`M0 0v-${h}l10 -5 11 5v${h}L11 5Z`}
              fill={["#d4ed96", "#6cd5ae", "#aff061"][i]}
            />
            <path
              d={`M11 5v-${h}l10 -5v${h}Z`}
              fill={["#8cbf70", "#318c79", "#70ad4c"][i]}
            />
            <path
              d={`M0 -${h}l10 -5 11 5-10 5Z`}
              fill={["#efffd1", "#adf6dc", "#dcf997"][i]}
            />
          </g>
        ))}
      </g>
      <path
        d="M180 15q0 9 9 9-9 0-9 9 0-9-9-9 9 0 9-9M79 16q0 7 7 7-7 0-7 7 0-7-7-7 7 0 7-7"
        fill="#c2eb68"
        stroke="#44734c"
        strokeWidth="1.3"
      />
    </svg>
  );
}
