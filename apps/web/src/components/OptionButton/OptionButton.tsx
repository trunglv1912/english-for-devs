import styles from "./OptionButton.module.css";

export type OptionMark = "right" | "wrong" | "faded" | null;

type OptionButtonProps = {
  name: string;
  label: string;
  checked: boolean;
  disabled: boolean;
  mark: OptionMark;
  onChange: () => void;
};

export function OptionButton({ name, label, checked, disabled, mark, onChange }: OptionButtonProps) {
  return (
    <label className={`${styles.option} ${mark ? styles[mark] : ""}`}>
      <input type="radio" name={name} value={label} checked={checked} disabled={disabled} onChange={onChange} className={styles.radio} />
      <span className={styles.label}>{label}</span>
    </label>
  );
}
