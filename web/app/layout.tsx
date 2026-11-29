import "./style.css";
export const metadata = { title: "ProblemRadar · 동남권 창업 리서치" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
