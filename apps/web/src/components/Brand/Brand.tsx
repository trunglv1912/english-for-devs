import { productName } from "@/platform/product";
import styles from "./Brand.module.css";

export function Brand() {
  return (
    <span className={styles.brand}>
      <span className={styles.mark} aria-hidden="true">
        <svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <path d="M2 3.5h8M2 6h6M2 8.5h4" />
        </svg>
      </span>
      <span>{productName}</span>
    </span>
  );
}
