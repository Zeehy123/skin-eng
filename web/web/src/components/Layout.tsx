import type { ReactNode } from "react";

interface Props {
  brandName: string;
  disclaimer: string;
  children: ReactNode;
}

export default function Layout({ brandName, disclaimer, children }: Props) {
  return (
    <div className="page">
      <header className="header">
        <span className="brand">{brandName}</span>
      </header>
      <main className="main">{children}</main>
      {disclaimer && <footer className="disclaimer">{disclaimer}</footer>}
    </div>
  );
}
