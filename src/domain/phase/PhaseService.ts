export interface PhaseService {
  start(): void;
  conclude(): void;
  handoff(): void;
}