export function Logo({ className = 'h-8 w-8' }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 36 36"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <rect width="36" height="36" rx="9" fill="url(#atool-logo-grad)" />
      <path
        d="M11 25L16.5 11H19.5L25 25H21.7L20.5 21.8H15.5L14.3 25H11ZM16.4 19.1H19.6L18 14.5L16.4 19.1Z"
        fill="white"
      />
      <circle cx="27" cy="10" r="2.5" fill="#A5B4FC" />
      <defs>
        <linearGradient
          id="atool-logo-grad"
          x1="0"
          y1="0"
          x2="36"
          y2="36"
          gradientUnits="userSpaceOnUse"
        >
          <stop stopColor="#4F46E5" />
          <stop offset="1" stopColor="#3730A3" />
        </linearGradient>
      </defs>
    </svg>
  );
}
