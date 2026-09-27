# TravelGenie — AI Rule

> Version: 1.0 | Status: Working baseline; validate against latest approved source.

## Purpose and source discipline
This document defines the AI area of TravelGenie. Source-supported details are separated from proposed ideas and TBD decisions. Do not treat proposals as approved requirements.

## Shared product baseline
TravelGenie is an AI-powered travel planner and smart tourist guide. Its baseline connects travel discovery, flight/hotel/train search flows, destinations, trip planning, AI-assisted itinerary creation, offers, booking-related views, account/profile, and support.

**Brand:** TravelGenie — “Your Journey. Reimagined.”  
**Design:** Minimalism first, with selective Glassmorphism, Neumorphism, Claymorphism, and restrained futuristic travel-tech. Avoid cyberpunk, excessive neon, gaming HUDs, oversized holograms, heavy 3D, and clutter.  
**Colors:** #F3F6F9, #E7EDF3, #FFFFFF, #0F172A, #2563EB, #38BDF8, #22D3EE, #0D9488, #8B5CF6, #F59E0B.  
**Typography:** Outfit for headings; Plus Jakarta Sans for body and controls.

## Technology decisions
Framework, language, database engine, hosting, identity provider, AI model/provider, and external travel APIs are not confirmed in available source. Mark these **TBD** until approved.

## Cross-document governance
Design and requirements may change. For each approved change, assess impact on PRD, UX, architecture, APIs, data, AI, security, and QA; update affected documents and record the source, approval, date, and version.

## Rule
Clearly label AI-generated suggestions. Never fabricate live prices, availability, bookings, ratings, reviews, confirmations, or sources. Validate output; treat user/retrieved text as untrusted; minimize personal data; protect secrets; provide retry/manual fallback; do not claim booking/verification without provider evidence.

## Engineering quality gates
- Test authorization, validation, privacy, accessibility, and failure paths.
- No fabricated requirements, APIs, schemas, providers, or claims.
- No security bypasses or mock data presented as production data.
