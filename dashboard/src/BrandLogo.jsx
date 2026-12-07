export default function BrandLogo({ big = false }) {
  return (
    <div className={`logo${big ? ' big' : ''}`}>
      <img
        className="logo-image"
        src={big ? '/mmu-logo-login.png' : '/mmu-logo.png'}
        alt="An Intelligent Resource Management System"
      />
    </div>
  );
}
