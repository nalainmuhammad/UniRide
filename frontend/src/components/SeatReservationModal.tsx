"use client";

import React, { useState } from "react";
import { X, Check, Sparkles, UserCheck, Armchair } from "lucide-react";
import { reserveSeat } from "@/lib/api";

interface SeatReservationModalProps {
  isOpen: boolean;
  onClose: () => void;
  busNumber?: string;
  busId?: number;
  routeId?: number;
}

export default function SeatReservationModal({
  isOpen,
  onClose,
  busNumber = "BUS-01",
  busId = 1,
  routeId = 1,
}: SeatReservationModalProps) {
  const [selectedSeat, setSelectedSeat] = useState<number | null>(6);
  const [isBooking, setIsBooking] = useState(false);
  const [bookingSuccess, setBookingSuccess] = useState<string | null>(null);

  if (!isOpen) return null;

  // Occupied seats
  const occupiedSeats = new Set([
    1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 15, 16, 17, 18, 21, 22, 23, 24, 25, 28, 29, 30, 31, 32, 33, 34,
  ]);

  const handleConfirmReservation = async () => {
    if (!selectedSeat) return;
    setIsBooking(true);
    const res = await reserveSeat(busId, routeId, selectedSeat);
    setIsBooking(false);
    setBookingSuccess(res.message || `Seat #${selectedSeat} successfully allocated!`);
    setTimeout(() => {
      setBookingSuccess(null);
      onClose();
    }, 1800);
  };

  // 10 rows of 4 seats = 40 seats, arranged in 2 pairs per row with an aisle
  const rows = Array.from({ length: 10 }, (_, r) => {
    const start = r * 4 + 1;
    return {
      left: [start, start + 1],
      right: [start + 2, start + 3],
    };
  });

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal-content max-w-md max-h-[90vh] flex flex-col p-6 shadow-2xl relative"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Close Button */}
        <button
          onClick={onClose}
          aria-label="Close modal"
          className="absolute top-4 right-4 flex h-8 w-8 items-center justify-center rounded-full bg-[var(--ice-blue-light)] text-[var(--navy)] hover:bg-[var(--ice-blue)] transition-colors z-20"
        >
          <X className="h-4 w-4" />
        </button>

        {/* Modal Header (Fixed) */}
        <div className="flex items-center gap-3 pb-3 border-b border-[var(--ice-blue)] shrink-0">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[var(--sapphire)] text-white shadow-md shadow-blue-500/20 shrink-0">
            <Armchair className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-[var(--navy)] font-display">
              Reserve Seat • {busNumber}
            </h3>
            <p className="text-xs font-mono text-[var(--sapphire)] font-semibold flex items-center gap-1">
              <Sparkles className="h-3 w-3" />
              AVL Tree Balanced Load Engine
            </p>
          </div>
        </div>

        {bookingSuccess ? (
          <div className="py-12 flex flex-col items-center justify-center gap-3 text-center animate-[modalSlideUp_0.3s_ease-out]">
            <div className="w-16 h-16 rounded-3xl bg-emerald-100 text-emerald-600 flex items-center justify-center shadow-lg">
              <UserCheck className="h-8 w-8 animate-bounce" />
            </div>
            <div>
              <p className="text-lg font-bold text-[var(--navy)] font-display">{bookingSuccess}</p>
              <p className="text-xs text-[var(--text-secondary)] mt-1">
                Your cryptographic boarding pass is now updated with Seat #{selectedSeat}.
              </p>
            </div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 text-xs font-mono font-bold mt-2 border border-emerald-200">
              <Check className="h-3.5 w-3.5" /> Confirmed on Shuttle {busNumber}
            </div>
          </div>
        ) : (
          <>
            {/* Legend bar */}
            <div className="my-3 flex items-center justify-around rounded-xl bg-[var(--ice-blue-light)] py-2 px-3 text-xs font-mono shrink-0 border border-[var(--ice-blue)]">
              <div className="flex items-center gap-1.5">
                <div className="h-3.5 w-3.5 rounded-md bg-white border border-[var(--powder-blue)]" />
                <span className="text-[var(--text-secondary)]">Available</span>
              </div>
              <div className="flex items-center gap-1.5">
                <div className="h-3.5 w-3.5 rounded-md bg-[var(--navy)]" />
                <span className="text-[var(--text-secondary)]">Occupied</span>
              </div>
              <div className="flex items-center gap-1.5">
                <div className="h-3.5 w-3.5 rounded-md bg-[var(--sapphire)]" />
                <span className="text-[var(--sapphire)] font-bold">Selected</span>
              </div>
            </div>

            {/* Scrollable Bus Cabin Layout */}
            <div className="flex-1 overflow-y-auto pr-1 space-y-3 min-h-[260px] max-h-[340px] rounded-2xl border border-[var(--powder-blue)] bg-[var(--off-white)] p-3">
              {/* Front Cabin Indicator */}
              <div className="text-center py-1 bg-white rounded-xl border border-[var(--ice-blue)] text-[10px] font-mono text-[var(--text-secondary)] uppercase tracking-wider font-semibold">
                🚌 FRONT / DRIVER CABIN
              </div>

              {/* Rows */}
              <div className="space-y-2">
                {rows.map((row, rIdx) => (
                  <div key={rIdx} className="flex items-center justify-between gap-2">
                    {/* Left 2 seats */}
                    <div className="flex gap-2 flex-1 justify-end">
                      {row.left.map((seat) => {
                        const isOccupied = occupiedSeats.has(seat);
                        const isSelected = selectedSeat === seat;
                        return (
                          <button
                            key={seat}
                            type="button"
                            disabled={isOccupied}
                            onClick={() => setSelectedSeat(seat)}
                            className={`h-9 w-12 rounded-xl font-mono text-xs font-bold transition-all flex items-center justify-center ${
                              isOccupied
                                ? "bg-[var(--ice-blue-dark)] text-slate-500 cursor-not-allowed opacity-50"
                                : isSelected
                                ? "bg-[var(--sapphire)] text-white shadow-md shadow-blue-500/30 ring-2 ring-[var(--sapphire-light)] scale-105"
                                : "bg-white text-[var(--navy)] border border-[var(--powder-blue)] hover:border-[var(--sapphire)] hover:bg-[var(--ice-blue-light)] active:scale-95"
                            }`}
                          >
                            {seat}
                          </button>
                        );
                      })}
                    </div>

                    {/* Aisle */}
                    <div className="w-6 text-center text-[9px] font-mono text-[var(--text-muted)] select-none">
                      |
                    </div>

                    {/* Right 2 seats */}
                    <div className="flex gap-2 flex-1 justify-start">
                      {row.right.map((seat) => {
                        const isOccupied = occupiedSeats.has(seat);
                        const isSelected = selectedSeat === seat;
                        return (
                          <button
                            key={seat}
                            type="button"
                            disabled={isOccupied}
                            onClick={() => setSelectedSeat(seat)}
                            className={`h-9 w-12 rounded-xl font-mono text-xs font-bold transition-all flex items-center justify-center ${
                              isOccupied
                                ? "bg-[var(--ice-blue-dark)] text-slate-500 cursor-not-allowed opacity-50"
                                : isSelected
                                ? "bg-[var(--sapphire)] text-white shadow-md shadow-blue-500/30 ring-2 ring-[var(--sapphire-light)] scale-105"
                                : "bg-white text-[var(--navy)] border border-[var(--powder-blue)] hover:border-[var(--sapphire)] hover:bg-[var(--ice-blue-light)] active:scale-95"
                            }`}
                          >
                            {seat}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>

              {/* Rear Exit Indicator */}
              <div className="text-center py-1 bg-white rounded-xl border border-[var(--ice-blue)] text-[10px] font-mono text-[var(--text-secondary)] uppercase tracking-wider font-semibold">
                🚪 REAR EXIT
              </div>
            </div>

            {/* Bottom Actions (Fixed at bottom) */}
            <div className="pt-3 mt-2 border-t border-[var(--ice-blue)] flex items-center justify-between shrink-0">
              <div>
                <span className="text-[11px] text-[var(--text-muted)] block">Selected Assignment:</span>
                <span className="font-mono text-sm font-extrabold text-[var(--navy)]">
                  {selectedSeat ? `Seat #${selectedSeat}` : "None"}
                </span>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={onClose}
                  className="btn btn-secondary btn-sm text-xs"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={!selectedSeat || isBooking}
                  onClick={handleConfirmReservation}
                  className="btn btn-primary btn-sm flex items-center gap-1.5 font-semibold text-xs shadow-md"
                >
                  <Check className="h-4 w-4" />
                  <span>{isBooking ? "Allocating..." : "Confirm Seat"}</span>
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
