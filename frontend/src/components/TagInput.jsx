import { useState } from "react";

export default function TagInput({ values, onChange, placeholder }) {
  const [text, setText] = useState("");

  function add() {
    const newItems = text
      .split(",")
      .map((t) => t.trim())
      .filter((t) => t && !values.some((v) => v.toLowerCase() === t.toLowerCase()));
    if (newItems.length) onChange([...values, ...newItems]);
    setText("");
  }

  function onKeyDown(e) {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      add();
    }
    if (e.key === "Backspace" && !text && values.length) {
      onChange(values.slice(0, -1));
    }
  }

  return (
    <div className="tag-input">
      {values.map((value) => (
        <span className="tag" key={value}>
          {value}
          <button onClick={() => onChange(values.filter((v) => v !== value))} title="Remove">
            ×
          </button>
        </span>
      ))}
      <input
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={onKeyDown}
        onBlur={add}
        placeholder={placeholder}
      />
    </div>
  );
}
