"use client";
import { useState } from "react";
import Link from "next/link";
import { ArrowUpRight, BusFront, Menu, X } from "lucide-react";
export default function PublicHeader() {
  const [open, setOpen] = useState(false);
  return (
    <header className="public-header">
      <Link href="/" className="brand" aria-label="UniRide home">
        <span className="brand-symbol">
          <BusFront size={21} />
        </span>
        <strong>UniRide</strong>
        <small>Campus transport</small>
      </Link>
      <nav
        className={open ? "public-nav open" : "public-nav"}
        aria-label="Main navigation"
      >
        <Link href="/#how-it-works" onClick={() => setOpen(false)}>
          The experience
        </Link>
        <Link href="/schedules">Schedules</Link>
        <Link href="/#campus-map" onClick={() => setOpen(false)}>
          Campus map
        </Link>
        <Link href="/help">Help</Link>
      </nav>
      <div className="header-actions">
        <Link href="/login" className="primary">
          Sign in
          <ArrowUpRight size={15} />
        </Link>
        <button
          className="icon-button public-menu"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          {open ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>
    </header>
  );
}
