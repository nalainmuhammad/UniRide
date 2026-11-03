"use client";
import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  BusFront,
  MapPin,
  Ticket,
  CalendarDays,
  Radio,
  Check,
} from "lucide-react";
import {
  fetchBuses,
  fetchRoutes,
  fetchStops,
  BusTelemetry,
  TransitRoute,
  TransitStop,
} from "@/lib/api";
import PublicHeader from "@/components/PublicHeader";
import JourneyVisual from "@/components/JourneyVisual";
import { Reveal, AnimatedTabs } from "@/components/Motion";
const LiveMap = dynamic(() => import("@/components/LiveMap"), {
  ssr: false,
  loading: () => (
    <div className="map-canvas empty-state">Loading campus map…</div>
  ),
});
const experiences = {
  student: {
    title: "Your day. Your way there.",
    description:
      "Check your timetable, choose your seat, and keep your boarding pass in one place. A little less planning. A little more campus.",
    actions: [
      "Find morning and evening trips",
      "Reserve a seat or join the waitlist",
      "Open your secure boarding pass",
    ],
    label: "Create a student account",
    href: "/signup",
    icon: Ticket,
  },
  driver: {
    title: "A clearer view of your shift.",
    description:
      "Start with your assigned trips. Check passengers in, share your location, and keep the transport office informed along the way.",
    actions: [
      "Start and finish your assigned shift",
      "Scan passes and record boarding",
      "Share location and report an incident",
    ],
    label: "Driver sign in",
    href: "/login",
    icon: BusFront,
  },
  office: {
    title: "The whole network. In focus.",
    description:
      "Bring students, vehicles, routes, and records together. Keep daily operations organised and use attendance data to plan ahead.",
    actions: [
      "Manage your campus transport network",
      "Review attendance and feedback",
      "Export reports and explore demand",
    ],
    label: "Transport office sign in",
    href: "/login",
    icon: Radio,
  },
};
export default function Home() {
  const [buses, setBuses] = useState<BusTelemetry[]>([]),
    [routes, setRoutes] = useState<TransitRoute[]>([]),
    [stops, setStops] = useState<TransitStop[]>([]),
    [error, setError] = useState(""),
    [loaded, setLoaded] = useState(false);
  const [audience, setAudience] = useState<keyof typeof experiences>("student");
  const experience = experiences[audience];
  const ExperienceIcon = experience.icon;
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [b, r, s] = await Promise.all([
          fetchBuses(),
          fetchRoutes(),
          fetchStops(),
        ]);
        if (active) {
          setBuses(b.filter((x) => x.is_active));
          setRoutes(r.filter((x) => x.is_active));
          setStops(s);
          setError("");
          setLoaded(true);
        }
      } catch {
        if (active)
          setError(
            "Fleet information is temporarily unavailable. Please try again shortly.",
          );
      }
    }
    void load();
    const timer = setInterval(load, 20000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);
  return (
    <div className="public-site">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <PublicHeader />
      <main id="main">
        <section className="commute-hero">
          <div className="hero-intro">
            <span className="eyebrow">UNIRIDE / CAMPUS TRANSPORT</span>
            <h1>
              A better day.
              <br />
              <span>Starting with the ride.</span>
            </h1>
            <p>
              Find your route. Save your seat. Get to campus with one less thing
              on your mind.
            </p>
            <div className="hero-actions">
              <Link href="/schedules" className="primary">
                Explore your routes
                <ArrowRight size={17} />
              </Link>
              <Link href="/signup" className="text-button">
                Get started
                <ArrowUpRight size={17} />
              </Link>
            </div>
          </div>
          <JourneyVisual />
        </section>
        <section
          className="network-strip"
          aria-label="Campus transport network"
        >
          <div>
            <span className="eyebrow">ONE CONNECTED CAMPUS</span>
            <p>Your everyday network.</p>
          </div>
          <dl>
            <div>
              <dt>Active routes</dt>
              <dd>{loaded ? routes.length : "—"}</dd>
            </div>
            <div>
              <dt>Fleet vehicles</dt>
              <dd>{loaded ? buses.length : "—"}</dd>
            </div>
            <div>
              <dt>Pickup stops</dt>
              <dd>{loaded ? stops.length : "—"}</dd>
            </div>
          </dl>
        </section>
        <Reveal className="experience-section">
          <section id="how-it-works" className="experience-steps">
            <div>
              <span className="eyebrow">THE EVERYDAY, MADE EASIER</span>
              <h2>
                From your doorstep.
                <br />
                To your next chapter.
              </h2>
              <p>Three simple steps. One familiar journey.</p>
              <Link className="text-button" href="/schedules">
                Find your next trip
                <ArrowUpRight size={17} />
              </Link>
            </div>
            <div className="step-list">
              {[
                [
                  CalendarDays,
                  "01",
                  "Make a plan.",
                  "Choose your route and check the morning or evening timetable.",
                ],
                [
                  Ticket,
                  "02",
                  "Make it your seat.",
                  "Reserve an available seat. If a trip is full, join the waitlist.",
                ],
                [
                  MapPin,
                  "03",
                  "Meet your ride.",
                  "Check the latest bus location and have your boarding pass ready.",
                ],
              ].map(([Icon, number, title, body]) => {
                const I = Icon as typeof BusFront;
                return (
                  <article key={String(number)}>
                    <span className="step-number">{String(number)}</span>
                    <div>
                      <I size={22} />
                      <h3>{String(title)}</h3>
                      <p>{String(body)}</p>
                    </div>
                  </article>
                );
              })}
            </div>
          </section>
        </Reveal>
        <Reveal className="audience-section">
          <section>
            <div className="section-title">
              <div>
                <span className="eyebrow">MADE FOR YOUR CAMPUS</span>
                <h2>Everyone has a place.</h2>
              </div>
              <AnimatedTabs
                label="Explore UniRide by role"
                panelId="experience-panel"
                tabs={[
                  ["student", "Students"],
                  ["driver", "Drivers"],
                  ["office", "Transport office"],
                ]}
                value={audience}
                onChange={(v) => setAudience(v as keyof typeof experiences)}
              />
            </div>
            <div
              id="experience-panel"
              className="audience-panel"
              role="tabpanel"
              aria-labelledby={`experience-panel-${audience}`}
              tabIndex={0}
              key={audience}
            >
              <div className="audience-symbol" aria-hidden="true">
                <ExperienceIcon strokeWidth={0.9} />
                <span>UNIRIDE / {audience.toUpperCase()}</span>
              </div>
              <div>
                <h3>{experience.title}</h3>
                <p>{experience.description}</p>
                <ul>
                  {experience.actions.map((item) => (
                    <li key={item}>
                      <Check size={16} />
                      {item}
                    </li>
                  ))}
                </ul>
                <Link href={experience.href} className="primary">
                  {experience.label}
                  <ArrowUpRight size={17} />
                </Link>
              </div>
            </div>
          </section>
        </Reveal>
        <Reveal className="landing-section map-section">
          <section id="campus-map">
            <div className="section-title">
              <div>
                <span className="eyebrow">
                  <Radio size={13} />
                  THE NETWORK
                </span>
                <h2>A campus that connects.</h2>
              </div>
              <Link href="/schedules" className="text-button">
                View schedules
                <ArrowUpRight size={17} />
              </Link>
            </div>
            {error && (
              <div className="notice error" role="alert">
                {error}
              </div>
            )}
            <LiveMap buses={buses} routes={routes} stops={stops} />
            <div className="map-footnote">
              <span>
                <span className="map-legend-dot" />
                Latest reported bus positions
              </span>
              <p>
                Refreshes every 20 seconds. Gray markers are older than 30
                seconds. Routes are schematic; the demonstration includes
                synthetic data.
              </p>
            </div>
          </section>
        </Reveal>
        <Reveal className="closing-section">
          <section>
            <span className="eyebrow">YOUR NEXT STOP</span>
            <h2>See you on campus.</h2>
            <p>Your journey starts with a student account.</p>
            <Link href="/signup" className="primary">
              Get started
              <ArrowRight size={17} />
            </Link>
          </section>
        </Reveal>
      </main>
      <footer className="public-footer">
        <Link href="/" className="brand">
          <BusFront />
          UniRide
        </Link>
        <p>Campus transport. Considered.</p>
        <nav aria-label="Footer">
          <Link href="/schedules">Schedules</Link>
          <Link href="/help">Help & privacy</Link>
          <Link href="/login">
            Staff sign in
            <ArrowUpRight size={13} />
          </Link>
        </nav>
        <span>© {new Date().getFullYear()} UniRide</span>
      </footer>
    </div>
  );
}
