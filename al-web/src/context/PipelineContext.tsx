import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import {
  firestorePipelineService,
  type PipelineApplication,
  type PipelineError,
  type PipelineService,
  type RiskTierState,
} from '../services/pipelineService';
import { useAuth } from './AuthContext';
import { CLIENTS_LOAD_TIMEOUT_MS } from './BrokerClientsContext';

export type PipelineState =
  | { status: 'loading' }
  | {
      status: 'ready';
      applications: PipelineApplication[];
      riskTierState: RiskTierState;
      riskTierError: PipelineError | null;
    }
  | { status: 'denied' }
  | { status: 'error' };

export const PipelineServiceContext = createContext<PipelineService>(firestorePipelineService);

const PipelineContext = createContext<PipelineState | null>(null);

interface PipelineProviderProps {
  children: ReactNode;
}

export function PipelineProvider({ children }: PipelineProviderProps) {
  const service = useContext(PipelineServiceContext);
  const { user } = useAuth();
  const underwriterUid = user?.uid ?? null;
  const [state, setState] = useState<PipelineState>({ status: 'loading' });

  useEffect(() => {
    // Drop the previous session's applications before the next subscription answers.
    setState({ status: 'loading' });

    if (!underwriterUid) {
      return;
    }

    // With Firestore unreachable neither an answer nor an error arrives; a late answer still replaces the error.
    let answered = false;
    const timeout = setTimeout(() => {
      if (!answered) {
        setState({ status: 'error' });
      }
    }, CLIENTS_LOAD_TIMEOUT_MS);

    const unsubscribe = service.subscribeToPipeline(
      (snapshot) => {
        answered = true;
        setState({ status: 'ready', ...snapshot });
      },
      (error) => {
        answered = true;
        setState({ status: error === 'permission-denied' ? 'denied' : 'error' });
      },
    );

    return () => {
      clearTimeout(timeout);
      unsubscribe();
    };
  }, [service, underwriterUid]);

  return <PipelineContext.Provider value={state}>{children}</PipelineContext.Provider>;
}

export function usePipeline() {
  const context = useContext(PipelineContext);

  if (!context) {
    throw new Error('usePipeline must be used inside PipelineProvider.');
  }

  return context;
}
