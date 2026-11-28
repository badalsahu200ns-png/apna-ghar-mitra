/**
 * Graceful fallback image generator for property listings.
 * Produces crisp SVG data URIs styled with brand colors when network or external image fails.
 */
export function getPropertyFallbackImage(propertyType: string = "Apartment", configuration: string = "2BHK"): string {
  const label = `${configuration} ${propertyType}`.trim();
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400" viewBox="0 0 600 400">
  <defs>
    <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B3C35" />
      <stop offset="100%" stop-color="#13856A" />
    </linearGradient>
  </defs>
  <rect width="600" height="400" fill="url(#grad)" />
  <circle cx="300" cy="160" r="54" fill="rgba(255,255,255,0.12)" />
  <path d="M260 185 L300 145 L340 185 V225 H260 Z" fill="#ffffff" />
  <rect x="288" y="195" width="24" height="30" fill="#0B3C35" />
  <text x="300" y="270" font-family="system-ui, -apple-system, sans-serif" font-size="20" font-weight="700" fill="#ffffff" text-anchor="middle">APNA GHAR MITRA</text>
  <text x="300" y="298" font-family="system-ui, -apple-system, sans-serif" font-size="14" font-weight="500" fill="rgba(255,255,255,0.85)" text-anchor="middle">${label}</text>
  <text x="300" y="325" font-family="system-ui, -apple-system, sans-serif" font-size="11" fill="rgba(255,255,255,0.65)" text-anchor="middle">Demo • Illustrative Photograph</text>
</svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}
