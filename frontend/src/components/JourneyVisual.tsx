import { ArrowUpRight, BusFront, MapPin, Ticket } from "lucide-react";

/** Original schematic artwork. This is a product illustration, never live telemetry. */
export default function JourneyVisual() {
  return (
    <div
      className="journey-visual"
      aria-label="Illustrated journey from your neighbourhood to campus"
    >
      <div className="visual-heading">
        <span>THE CAMPUS CONNECTION</span>
        <span>01 — 03</span>
      </div>
      <svg
        className="route-artwork"
        viewBox="0 0 760 430"
        role="img"
        aria-label="A sapphire route connects a neighbourhood, a pickup stop and a university campus"
      >
        <g fill="none" stroke="#A6C5D7" strokeWidth="1" opacity=".5">
          <path d="M0 90H760M0 250H760M0 380H760M110 0V430M420 0V430M650 0V430" />
          <path
            d="M0 175H760M290 0V430M545 0V430"
            strokeWidth="14"
            stroke="#FFFFFF"
          />
        </g>
        <g fill="#FFFFFF" stroke="#A6C5D7" strokeWidth="1.5">
          <rect x="40" y="30" width="115" height="74" rx="12" />
          <rect x="180" y="40" width="65" height="65" rx="12" />
          <rect x="335" y="35" width="138" height="70" rx="12" />
          <rect x="630" y="160" width="90" height="125" rx="12" />
          <rect x="355" y="270" width="115" height="100" rx="12" />
          <rect x="40" y="305" width="135" height="85" rx="12" />
        </g>
        <g fill="#A6C5D7" opacity=".5">
          <circle cx="220" cy="340" r="16" />
          <circle cx="250" cy="363" r="12" />
          <circle cx="605" cy="338" r="16" />
          <circle cx="631" cy="362" r="11" />
        </g>
        <path
          d="M85 230H220Q290 230 290 300V325Q290 405 370 405H470Q545 405 545 330V142Q545 90 605 90H675"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth="17"
          strokeLinecap="round"
        />
        <path
          className="journey-route"
          d="M85 230H220Q290 230 290 300V325Q290 405 370 405H470Q545 405 545 330V142Q545 90 605 90H675"
          fill="none"
          stroke="#0F52BA"
          strokeWidth="5"
          strokeLinecap="round"
          pathLength="1"
        />
        <g fill="#FFFFFF" stroke="#0F52BA" strokeWidth="5">
          <circle cx="85" cy="230" r="10" />
          <circle cx="290" cy="325" r="10" />
          <circle cx="675" cy="90" r="10" />
        </g>
        <g fill="#000926" fontSize="13" fontFamily="inherit" fontWeight="600">
          <text x="42" y="205">
            Your neighbourhood
          </text>
          <text x="321" y="321">
            Your stop
          </text>
          <text x="612" y="57">
            Campus
          </text>
        </g>
        <g transform="translate(526 205)">
          <rect
            x="-11"
            y="-19"
            width="60"
            height="76"
            rx="18"
            fill="#000926"
            opacity=".08"
          />
          <rect x="0" y="-27" width="38" height="70" rx="12" fill="#0F52BA" />
          <rect x="5" y="-17" width="28" height="18" rx="4" fill="#D6E6F3" />
          <rect x="6" y="9" width="26" height="20" rx="3" fill="#000926" />
          <path
            d="M5 -23H10M28 -23H33M5 38H10M28 38H33"
            stroke="#FFFFFF"
            strokeWidth="3"
          />
        </g>
      </svg>
      <div className="visual-trip-card">
        <div className="visual-trip-icon">
          <BusFront size={25} />
        </div>
        <div>
          <span>ONE EVERYDAY JOURNEY</span>
          <strong>Home. Campus. Connected.</strong>
        </div>
        <ArrowUpRight size={23} />
      </div>
      <div className="visual-caption">
        <span>
          <MapPin size={13} /> A simpler way to get there
        </span>
        <span>
          <Ticket size={13} /> Plan · reserve · board
        </span>
      </div>
    </div>
  );
}
