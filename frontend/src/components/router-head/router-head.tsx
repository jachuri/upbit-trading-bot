import { component$ } from "@builder.io/qwik";
import { useDocumentHead, useLocation } from "@builder.io/qwik-city";

/**
 * The RouterHead component is placed inside of the document `<head>` element.
 */
export const RouterHead = component$(() => {
  const head = useDocumentHead();
  const loc = useLocation();

  return (
    <>
      <title>{head.title || "업비트 자동투자봇 대시보드"}</title>

      <link rel="canonical" href={loc.url.href} />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <meta name="description" content="업비트 자동투자봇 실시간 대시보드 - 실시간 트레이딩 현황, 포트폴리오 관리, 리스크 전략 선택" />
      <meta name="keywords" content="업비트, 자동투자, 트레이딩봇, 암호화폐, 대시보드, 실시간" />
      <meta name="author" content="Upbit Auto Trading Bot" />

      {/* Open Graph / Facebook */}
      <meta property="og:type" content="website" />
      <meta property="og:url" content={loc.url.href} />
      <meta property="og:title" content="업비트 자동투자봇 대시보드" />
      <meta property="og:description" content="실시간 암호화폐 자동투자 현황을 한눈에 확인하세요" />

      {/* Twitter */}
      <meta property="twitter:card" content="summary_large_image" />
      <meta property="twitter:url" content={loc.url.href} />
      <meta property="twitter:title" content="업비트 자동투자봇 대시보드" />
      <meta property="twitter:description" content="실시간 암호화폐 자동투자 현황을 한눈에 확인하세요" />

      {/* Favicon */}
      <link rel="icon" type="image/svg+xml" href="/favicon.svg" />

      {/* Mobile optimization */}
      <meta name="mobile-web-app-capable" content="yes" />
      <meta name="apple-mobile-web-app-capable" content="yes" />
      <meta name="apple-mobile-web-app-status-bar-style" content="default" />
      <meta name="apple-mobile-web-app-title" content="업비트 봇" />

      {/* Theme color */}
      <meta name="theme-color" content="#3b82f6" />

      {head.meta.map((m) => (
        <meta key={m.key} {...m} />
      ))}

      {head.links.map((l) => (
        <link key={l.key} {...l} />
      ))}

      {head.styles.map((s) => (
        <style key={s.key} {...s.props} dangerouslySetInnerHTML={s.style} />
      ))}

      {head.scripts.map((s) => (
        <script key={s.key} {...s.props} dangerouslySetInnerHTML={s.script} />
      ))}
    </>
  );
});