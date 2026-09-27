# TRAVELGENIE — COMPLETE APP & WEBSITE ANIMATION DESIGN

## 1. DESIGN OBJECTIVE

Create a premium, fluid, iPhone-inspired animated experience across the entire TravelGenie mobile application and website.

The design must feel modern, elegant, responsive, intuitive and professionally engineered. Animations must improve usability and provide meaningful interaction feedback rather than serve as unnecessary decoration.

Apply this design consistently across all existing and future screens.

## 2. VISUAL DESIGN SYSTEM

Use the approved TravelGenie visual identity:

* Minimalism as the primary layout foundation.
* Glassmorphism for selected cards, navigation elements and overlays.
* Neumorphism for restrained component details.
* Claymorphism for selected illustrations and onboarding elements.
* Restrained futuristic travel technology aesthetics.

Use the existing brand palette:

* #F3F6F9
* #E7EDF3
* #FFFFFF
* #0F172A
* #2563EB
* #38BDF8
* #22D3EE
* #0D9488
* #8B5CF6
* #F59E0B

Typography:

* Outfit for headings.
* Plus Jakarta Sans for body text and controls.

Avoid excessive neon, cyberpunk styling, heavy 3D effects, visual clutter, excessive gradients, emoji icons and distracting animations.

## 3. MOBILE APP — IPHONE-INSPIRED EXPERIENCE

Design the mobile app with native-feeling interactions and fluid transitions.

Include:

* Smooth navigation transitions.
* Elegant bottom tab navigation.
* Interactive swipe gestures where appropriate.
* Fluid bottom sheets and modal presentations.
* Responsive cards and expandable panels.
* Natural spring animations.
* Smooth search and filter interactions.
* Refined destination image transitions.
* Touch-responsive buttons and controls.
* Subtle loading, progress and success feedback.
* Safe-area-aware layouts and appropriate touch targets.

The interface should feel familiar to iPhone users without copying Apple's proprietary interface designs.

## 4. WEBSITE — COMPLETE ANIMATED EXPERIENCE

Apply the same design identity and interaction principles to the TravelGenie website.

Include:

* Smooth navigation and route transitions.
* Elegant hero-section entrance animations.
* Subtle image reveals and destination showcases.
* Interactive travel search forms.
* Animated destination and hotel cards.
* Refined dropdowns, menus, dialogs and tabs.
* Scroll-triggered reveals where they improve storytelling.
* Responsive layouts for desktop, tablet and mobile.
* Smooth but accessible interaction feedback.

Avoid excessive scroll hijacking, long entrance delays and effects that obstruct reading or navigation.

## 5. GLOBAL ANIMATION SYSTEM

Use consistent animation behavior throughout the application.

Suggested starting durations:

* Button feedback: 120–180 ms.
* Hover and focus: 150–220 ms.
* Dropdowns and dialogs: 180–280 ms.
* Page transitions: 250–400 ms.
* Staggered reveals: 40–70 ms between elements.
* Large image transitions: 400–700 ms.

Use appropriate easing and spring physics. Keep movement subtle, purposeful and consistent.

Use Motion as the primary animation library for compatible React interfaces. Use React Native Reanimated for native mobile animations if compatible with the selected mobile stack. Use GSAP only for specialized, complex timelines. Use Lottie selectively for illustrations.

Do not install or introduce libraries without checking the existing project dependencies and framework.

## 6. ANIMATE THE ENTIRE USER JOURNEY

Apply appropriate animations and interaction feedback to:

* Welcome and onboarding.
* Authentication and account screens.
* Home dashboard.
* Destination discovery.
* Search and filters.
* Flight, hotel and train results.
* Destination details.
* AI-assisted trip planning.
* Itinerary and saved trips.
* Offers and travel packages.
* Booking and checkout.
* Booking status and confirmation.
* Profile, settings and support.

Every implemented screen should have appropriate loading, empty, error, disabled, success and interactive states.

Never display a successful booking animation until the booking has actually been confirmed by the application.

## 7. MICRO-INTERACTIONS

Provide consistent feedback for:

* Buttons and clickable cards.
* Form validation and input focus.
* Selected filters and tabs.
* Search submission.
* Navigation changes.
* Expandable content.
* Loading and retry actions.
* Successful operations and recoverable errors.

Ensure that visual feedback is clear and does not rely exclusively on animation.

## 8. ACCESSIBILITY AND PERFORMANCE

* Respect the operating system's reduced-motion preference.
* Provide accessible labels, visible focus states and keyboard support on the website.
* Ensure readable text contrast over translucent surfaces.
* Keep animations responsive and avoid blocking user interactions.
* Minimize unnecessary rendering, layout shifts and expensive blur effects.
* Support touch interactions and different screen sizes.
* Avoid continuous decorative animations that consume unnecessary resources.
* Provide non-animated alternatives when appropriate.

## 9. IMPLEMENTATION RULES FOR ANTIGRAVITY

Before implementation:

1. Inspect the existing mobile app and website folders.
2. Read this animation design file.
3. Identify existing frameworks, dependencies and reusable components.
4. Apply the design to both frontends using appropriate platform-specific techniques.
5. Preserve existing functionality, project structure, security controls and approved requirements.
6. Reuse a consistent design system without forcing identical platform-specific components.
7. Do not replace working screens or introduce fabricated features.
8. Do not generate an unrelated standalone prototype instead of integrating into the actual project.

Implement incrementally, verify rendered screens in the browser or mobile simulator, test interactions, check responsive layouts and resolve errors.

## 10. FINAL DESIGN GOAL

TravelGenie should deliver a cohesive, premium, iPhone-inspired mobile experience and a matching professional animated website.

Every animation must have a purpose. The complete product must remain fast, accessible, maintainable, responsive and easy to use.

The approved visual identity and animation system must be reusable across the entire application and website, including future screens and design revisions.
