import { type FormEvent, type ReactNode, useEffect, useRef } from "react";

type Props = {
  title: string;
  onClose: () => void;
  onSubmit?: () => void;
  submitLabel?: string;
  busy?: boolean;
  error?: string | null;
  children: ReactNode;
  footer?: ReactNode;
};

/** Diálogo nativo (<dialog>): foco atrapado, Escape para cerrar y fondo inerte sin librerías. */
export function Modal({ title, onClose, onSubmit, submitLabel = "Guardar", busy, error, children, footer }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  // Sin cleanup que llame close(): en StrictMode el efecto corre dos veces y el evento "close"
  // cerraría el diálogo recién abierto. Al desmontarse, el <dialog> sale del DOM y del top layer solo.
  useEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
  }, []);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    onSubmit?.();
  };

  return (
    <dialog ref={ref} className="modal" onClose={onClose} onCancel={onClose} aria-labelledby="modal-title">
      <form method="dialog" onSubmit={submit}>
        <header>
          <h2 id="modal-title">{title}</h2>
          <button type="button" className="ghost sm" aria-label="Cerrar" onClick={onClose}>
            ×
          </button>
        </header>
        <div className="modal-body">{children}</div>
        {error && (
          <p className="err" role="alert">
            {error}
          </p>
        )}
        <footer>
          {footer}
          <span className="grow" />
          <button type="button" className="ghost" onClick={onClose}>
            Cancelar
          </button>
          {onSubmit && (
            <button className="pri" disabled={busy}>
              {busy ? "Guardando…" : submitLabel}
            </button>
          )}
        </footer>
      </form>
    </dialog>
  );
}
