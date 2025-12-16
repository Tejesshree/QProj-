import React from "react";
import "./Modal.css";

export default function Modal({ visible, title, children, onClose }) {
  if (!visible) return null;

  return (
    <div className="modal-overlay">
      <div className="modal-box">
        <div className="modal-header">
          <h2>{title}</h2>
          <button className="modal-close" onClick={onClose}>✖</button>
        </div>

        <div className="modal-content">{children}</div>
      </div>
    </div>
  );
}
