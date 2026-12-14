# Roadmap

This roadmap describes product intent, not a release promise. Priorities should change in response to user feedback and source reliability.

## MVP — local job discovery

- [x] Local web interface and SQLite storage
- [x] RemoteOK feed adapter with manual refresh
- [x] Candidate preferences and explainable deterministic matching
- [x] Save, applied, and dismiss statuses
- [ ] Add a starter regression suite and repeatable quality workflow
- [ ] Improve accessibility and keyboard-only navigation
- [ ] Document source behavior, attribution, and feed failure recovery

## Next — dependable daily use

- [ ] Duplicate detection across sources and stable external identifiers
- [ ] Search, date, and score filters
- [ ] Export and backup of local data
- [ ] Add a second source only after reviewing its API and usage terms
- [ ] Optional Docker packaging with safe local-only defaults

## Later — contributor-led extensions

- [ ] Adapter interface and adapter author guide
- [ ] User-configurable scoring weights and score explanations
- [ ] Optional AI-assisted job analysis behind explicit user configuration
- [ ] Internationalization and salary normalization by currency

## Out of scope for the MVP

- Automatic applications or messaging employers
- Uploading candidate profiles to a hosted service
- Treating a match score as a probability of being hired
