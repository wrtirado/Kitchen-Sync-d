import { FormEvent, ReactNode, useEffect } from "react";

export function Modal({
  title,
  children,
  onClose,
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
}) {
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div
        className="modal-card"
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="page-header-row">
          <h3>{title}</h3>
          <button type="button" className="ghost-button" onClick={onClose}>
            Close
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function FifoBreakdownTable({
  rows,
}: {
  rows: { lot_id: string; quantity_consumed: string; cost_consumed: string }[];
}) {
  if (rows.length === 0) return null;
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">Lot</th>
            <th scope="col">Qty</th>
            <th scope="col">Cost</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.lot_id}>
              <td>
                <code>{row.lot_id.slice(0, 8)}</code>
              </td>
              <td>{row.quantity_consumed}</td>
              <td>{row.cost_consumed}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function submitGuard(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
}
