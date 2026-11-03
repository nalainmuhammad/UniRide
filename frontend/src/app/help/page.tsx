import Link from "next/link";
import PublicHeader from "@/components/PublicHeader";
export default function HelpPage() {
  return (
    <>
      <PublicHeader />
      <main className="help-page">
        <span className="eyebrow">UNIRIDE SUPPORT</span>
        <h1>A little help along the way.</h1>
        <p>
          Answers to everyday questions about routes, reservations, and
          boarding.
        </p>
        <section>
          <h2>Your journey</h2>
          {[
            [
              "How do I get access?",
              "Students can create an account from the sign-up page. The transport office manages driver and administrator accounts, route assignments, and pass activation.",
            ],
            [
              "How do reservations work?",
              "Choose a scheduled trip and a service date within the next 30 days. Pick an available seat, or join the waitlist if the trip is full. A cancelled reservation makes its seat available to the next eligible waiting student.",
            ],
            [
              "When should I open my boarding pass?",
              "Open your pass just before boarding. Its signed QR token refreshes automatically and is valid for 30 seconds. The driver must scan it for the correct trip. A screenshot or printed pass expires on the same schedule.",
            ],
            [
              "What if the camera or network is unavailable?",
              "A driver can paste the pass token when camera access is unavailable. Network failures can be queued locally for retry, but expired passes cannot be accepted later. Ask the transport office to record a manual attendance correction when needed.",
            ],
            [
              "Why is a bus shown in gray?",
              "Its last location is older than 30 seconds. Location sharing must be enabled by the driver. Historical synthetic GPS data is labelled and does not represent a bus currently moving.",
            ],
            [
              "How do I correct my attendance or account details?",
              "Update your contact details from My profile. Contact your campus transport office for attendance corrections, account recovery, pass activation, or route and bus assignments.",
            ],
          ].map(([question, answer]) => (
            <details key={question}>
              <summary>{question}</summary>
              <p>{answer}</p>
            </details>
          ))}
        </section>
        <section id="privacy">
          <h2>Your information</h2>
          <p>
            UniRide stores account and transport records, including route
            assignments, reservations, attendance, feedback, and location
            reports sent by drivers. Students can view their own records;
            assigned drivers and the transport office have access required for
            transport operations.
          </p>
          <p>
            Camera access is requested only when a driver opens the scanner.
            Decoded passes are submitted to UniRide for verification. Driver
            location is shared only after the driver enables it, while the page
            is open. The map loads tiles from OpenStreetMap.
          </p>
          <p>
            The included research dataset is synthetic. Its names and contact
            details do not identify real students. Ask your institution's
            transport office about retention and account support before using
            real student records. Institution-specific contact details have not
            been configured in this demonstration.
          </p>
        </section>
        <p>
          <Link className="text-button" href="/schedules">
            Back to schedules →
          </Link>
        </p>
      </main>
    </>
  );
}
