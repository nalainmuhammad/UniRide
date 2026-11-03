"use client";
import { Dialog, MutationForm } from "./RecordManager";
export default function FeedbackModal({
  onClose,
  onSaved,
}: {
  onClose: () => void;
  onSaved: () => void;
}) {
  return (
    <Dialog title="How was your ride?" onClose={onClose}>
      <MutationForm
        path="/transit/feedbacks/"
        fields={[
          {
            name: "rating",
            label: "Rating",
            type: "select",
            options: [1, 2, 3, 4, 5].map((n) => ({
              value: String(n),
              label: n + " / 5",
            })),
          },
          {
            name: "category",
            label: "Category",
            type: "select",
            options: [
              "PUNCTUALITY",
              "DRIVING",
              "COMFORT",
              "CROWDING",
              "OTHER",
            ].map((n) => ({ value: n, label: n.toLowerCase() })),
          },
          { name: "comment", label: "Your experience", type: "textarea" },
        ]}
        submitLabel="Send feedback"
        onSaved={() => {
          onSaved();
          onClose();
        }}
      />
    </Dialog>
  );
}
