import React from 'react';

export type GlassTier = 1 | 2 | 3;

export interface GlassSurfaceProps extends React.HTMLAttributes<HTMLElement> {
  tier?: GlassTier;
  as?: 'div' | 'section' | 'aside' | 'article' | 'header' | 'footer' | 'nav';
  children: React.ReactNode;
}

export const GlassSurface = React.forwardRef<HTMLElement, GlassSurfaceProps>(
  function GlassSurface(
    { tier = 2, as: Component = 'div', className = '', children, ...rest },
    ref,
  ) {
    const classes = ['glass-surface', `glass-${tier}`, className]
      .filter(Boolean)
      .join(' ');

    return React.createElement(
      Component,
      {
        ref,
        className: classes,
        'data-glass-tier': String(tier),
        ...rest,
      },
      children,
    );
  },
);
