"use client";
import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";

/** Content remains readable without JavaScript and when reduced motion is enabled. */
export function Reveal({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const element = ref.current;
    if (
      !element ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    )
      return;
    // Do not hide a section already on screen during hydration.
    if (element.getBoundingClientRect().top < window.innerHeight) return;
    element.classList.add("reveal-pending");
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          element.classList.remove("reveal-pending");
          observer.disconnect();
        }
      },
      { threshold: 0.08 },
    );
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return (
    <div ref={ref} className={`reveal ${className}`}>
      {children}
    </div>
  );
}

/** A single highlight moves between actual button bounds; labels never shift. */
export function MotionNavigation({
  children,
  value,
  label,
}: {
  children: ReactNode;
  value: string;
  label: string;
}) {
  const ref = useRef<HTMLElement>(null);
  const [marker, setMarker] = useState({ top: 0, height: 0 });
  useLayoutEffect(() => {
    const nav = ref.current;
    if (!nav) return;
    const measure = () => {
      const active = nav.querySelector<HTMLButtonElement>(
        '[aria-current="page"]',
      );
      if (active)
        setMarker({ top: active.offsetTop, height: active.offsetHeight });
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(nav);
    return () => observer.disconnect();
  }, [value]);
  return (
    <nav ref={ref} className="motion-navigation" aria-label={label}>
      <span
        aria-hidden="true"
        className="nav-selection"
        style={{
          height: marker.height,
          transform: `translateY(${marker.top}px)`,
        }}
      />
      {children}
    </nav>
  );
}

export function AnimatedTabs({
  tabs,
  value,
  onChange,
  label,
  panelId,
}: {
  tabs: readonly (readonly [string, string])[];
  value: string;
  onChange: (value: string) => void;
  label: string;
  panelId: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [marker, setMarker] = useState({ left: 0, width: 0 });
  useLayoutEffect(() => {
    const list = ref.current;
    if (!list) return;
    const measure = () => {
      const active = list.querySelector<HTMLButtonElement>(
        '[aria-selected="true"]',
      );
      if (active)
        setMarker({ left: active.offsetLeft, width: active.offsetWidth });
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(list);
    return () => observer.disconnect();
  }, [value]);
  return (
    <div className="tab-scroll">
      <div
        ref={ref}
        className="animated-tabs"
        role="tablist"
        aria-label={label}
      >
        <span
          aria-hidden="true"
          className="tab-selection"
          style={{
            width: marker.width,
            transform: `translateX(${marker.left}px)`,
          }}
        />
        {tabs.map(([id, text], index) => (
          <button
            key={id}
            id={`${panelId}-${id}`}
            role="tab"
            aria-selected={id === value}
            aria-controls={panelId}
            tabIndex={id === value ? 0 : -1}
            onClick={() => onChange(id)}
            onKeyDown={(event) => {
              if (
                !["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)
              )
                return;
              event.preventDefault();
              const next =
                event.key === "Home"
                  ? 0
                  : event.key === "End"
                    ? tabs.length - 1
                    : (index +
                        (event.key === "ArrowRight" ? 1 : -1) +
                        tabs.length) %
                      tabs.length;
              onChange(tabs[next][0]);
              ref.current
                ?.querySelectorAll<HTMLButtonElement>("button")
                [next].focus();
            }}
          >
            {text}
          </button>
        ))}
      </div>
    </div>
  );
}
