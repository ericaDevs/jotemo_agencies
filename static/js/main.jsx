import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  ArrowRight,
  BadgeCheck,
  Bath,
  BedDouble,
  Briefcase,
  Building2,
  CarFront,
  Check,
  ChevronLeft,
  ChevronRight,
  Compass,
  House,
  KeyRound,
  MapPin,
  Menu,
  Ruler,
  X,
} from 'lucide-react';

const icons = {
  ArrowRight,
  BadgeCheck,
  Bath,
  BedDouble,
  Briefcase,
  Building2,
  CarFront,
  Check,
  ChevronLeft,
  ChevronRight,
  Compass,
  House,
  KeyRound,
  MapPin,
  Ruler,
};

document.querySelectorAll('[data-lucide-icon]').forEach((container) => {
  const Icon = icons[container.dataset.lucideIcon];
  if (!Icon) {
    throw new Error(`Unknown Lucide icon: ${container.dataset.lucideIcon}`);
  }

  createRoot(container).render(
    <Icon className={container.className} aria-hidden="true" focusable="false" />,
  );
});

function MobileMenuToggle() {
  const [isOpen, setIsOpen] = useState(false);

  function toggleMenu() {
    setIsOpen((open) => {
      const nextOpen = !open;
      document.getElementById('mobile-menu')?.classList.toggle('hidden', !nextOpen);
      return nextOpen;
    });
  }

  const Icon = isOpen ? X : Menu;
  return (
    <button
      type="button"
      id="mobile-menu-toggle"
      aria-label={isOpen ? 'Close navigation menu' : 'Open navigation menu'}
      aria-expanded={isOpen}
      aria-controls="mobile-menu"
      onClick={toggleMenu}
      className="w-10 h-10 rounded border border-light-outline-variant bg-light-surface text-forest-green hover:bg-light-primary-container flex items-center justify-center transition-colors duration-150"
    >
      <Icon className="w-5 h-5" aria-hidden="true" focusable="false" />
    </button>
  );
}

const menuRoot = document.getElementById('mobile-menu-toggle-root');
if (menuRoot) {
  createRoot(menuRoot).render(<MobileMenuToggle />);
}
