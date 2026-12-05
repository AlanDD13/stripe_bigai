// SpendLock brand mark: the "S" padlock (public/brand-mark.png, transparent background).
// Used in the app header and on /pitch. Decorative: the link around it carries the label.
export default function BrandMark({ size = 30, className = '' }) {
  return <img className={`brand-mark ${className}`.trim()} src="/brand-mark.png" width={size} height={size} alt="" aria-hidden="true" />;
}
