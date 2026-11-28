import Link from "next/link";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import styles from "./Button.module.css";

type Variant = "primary" | "secondary" | "tertiary" | "danger" | "link";
type Size = "large" | "medium";

function classes(variant: Variant, size: Size, block: boolean): string {
  return [styles.button, styles[variant], styles[size], block ? styles.block : ""].filter(Boolean).join(" ");
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: Size; block?: boolean };

export function Button({ variant = "primary", size = "large", block = false, type = "button", ...props }: ButtonProps) {
  return <button type={type} className={classes(variant, size, block)} {...props} />;
}

type ButtonLinkProps = { href: string; children: ReactNode; variant?: Variant; size?: Size; block?: boolean };

export function ButtonLink({ href, children, variant = "primary", size = "large", block = false }: ButtonLinkProps) {
  return (
    <Link href={href} className={classes(variant, size, block)}>
      {children}
    </Link>
  );
}
