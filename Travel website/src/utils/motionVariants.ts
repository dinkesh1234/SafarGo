import { Transition, Variants } from 'motion/react';

// Motion Timing Tokens
export const TRANSITION_FAST: Transition = { duration: 0.18, ease: [0.25, 0.1, 0.25, 1] };
export const TRANSITION_MEDIUM: Transition = { duration: 0.3, ease: [0.25, 0.1, 0.25, 1] };
export const TRANSITION_SLOW: Transition = { duration: 0.5, ease: [0.25, 0.1, 0.25, 1] };
export const SPRING_TACTILE: Transition = { type: 'spring', stiffness: 400, damping: 25 };
export const SPRING_BOUNCE: Transition = { type: 'spring', stiffness: 300, damping: 18 };

// Reusable Motion Variants
export const fadeInUp: Variants = {
  hidden: { opacity: 0, y: 24 },
  visible: { opacity: 1, y: 0, transition: TRANSITION_MEDIUM },
};

export const staggerContainer: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.08,
      delayChildren: 0.1,
    },
  },
};

export const scaleSpring: Variants = {
  hidden: { opacity: 0, scale: 0.92 },
  visible: { opacity: 1, scale: 1, transition: SPRING_BOUNCE },
  tap: { scale: 0.96, transition: SPRING_TACTILE },
};

export const glassCardHover: Variants = {
  initial: { y: 0, boxShadow: '0 8px 24px rgba(15, 23, 42, 0.08)' },
  hover: {
    y: -6,
    boxShadow: '0 20px 40px rgba(37, 99, 235, 0.15)',
    transition: TRANSITION_FAST,
  },
  tap: { scale: 0.98, transition: SPRING_TACTILE },
};

export const modalBackdrop: Variants = {
  hidden: { opacity: 0, backdropFilter: 'blur(0px)' },
  visible: { opacity: 1, backdropFilter: 'blur(12px)', transition: TRANSITION_MEDIUM },
  exit: { opacity: 0, backdropFilter: 'blur(0px)', transition: TRANSITION_FAST },
};

export const modalContent: Variants = {
  hidden: { opacity: 0, scale: 0.92, y: 20 },
  visible: { opacity: 1, scale: 1, y: 0, transition: SPRING_BOUNCE },
  exit: { opacity: 0, scale: 0.95, y: 15, transition: TRANSITION_FAST },
};
