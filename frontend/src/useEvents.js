import { useCallback, useEffect, useRef, useState } from 'react';
import { errorMessage, eventsPath, request } from './api.js';

export default function useEvents() {
  const [data, setData] = useState(null);
  const [connected, setConnected] = useState(false);
  const [lastSync, setLastSync] = useState(null);
  const [connectionError, setConnectionError] = useState('');
  const [actionError, setActionError] = useState('');
  const [notice, setNotice] = useState(null);
  const [pending, setPending] = useState('');
  const epoch = useRef(0);
  const busy = useRef(false);
  const mounted = useRef(true);
  const announce = useCallback((message, tone = 'success') => setNotice({ message, tone }), []);
  const dismissNotice = useCallback(() => setNotice(null), []);

  const accept = useCallback((snapshot) => {
    if (!snapshot || !Array.isArray(snapshot.orders) || !Array.isArray(snapshot.log)) {
      throw new Error('The server returned an unexpected response. Check the backend version.');
    }
    if (!mounted.current) return;
    setData(snapshot);
    setConnected(true);
    setConnectionError('');
    setLastSync(new Date());
  }, []);

  const refresh = useCallback(async (signal) => {
    if (busy.current) return;
    const version = epoch.current;
    try {
      const snapshot = await request(eventsPath, { signal });
      if (version === epoch.current && mounted.current) accept(snapshot);
    } catch (error) {
      if (signal?.aborted || version !== epoch.current || !mounted.current) return;
      setConnected(false);
      setConnectionError(errorMessage(error));
    }
  }, [accept]);

  useEffect(() => {
    mounted.current = true;
    const controller = new AbortController();
    let timer;
    const poll = async () => {
      await refresh(controller.signal);
      if (!controller.signal.aborted) timer = setTimeout(poll, 1000);
    };
    poll();
    return () => {
      mounted.current = false;
      controller.abort();
      clearTimeout(timer);
    };
  }, [refresh]);

  const mutate = useCallback(async (key, path, body, successMessage) => {
    if (busy.current) return false;
    busy.current = true;
    epoch.current += 1;
    setPending(key);
    setActionError('');
    setNotice(null);
    let succeeded = false;
    try {
      const result = await request(path, { method: 'POST', body });
      succeeded = true;
      // Apply only server-confirmed changes; an older in-flight poll is discarded.
      if (result?.order_id) {
        setData((current) => {
          if (!current) return current;
          const orders = current.orders.map((order) => order.order_id === result.order_id ? result : order);
          const spent = orders.filter((o) => o.agent_id === current.mandate?.agent_id && ['held', 'captured', 'approved'].includes(o.decision))
            .reduce((sum, o) => sum + o.total_eur, 0);
          return { ...current, orders, spent_eur: Math.round(spent * 100) / 100 };
        });
      } else if (result?.domain && result?.status) {
        setData((current) => current ? {
          ...current,
          merchants: [...(current.merchants || []).filter((shop) => shop.domain !== result.domain), result],
        } : current);
      } else if (key === 'policy') {
        setData((current) => current ? { ...current, mandate: result } : current);
      } else if (key === 'reset') {
        setData((current) => current ? { ...current, orders: [], log: [], spent_eur: 0 } : current);
      }
      announce(successMessage);
    } catch (error) {
      setActionError(errorMessage(error));
    }
    try {
      accept(await request(eventsPath));
    } catch (error) {
      setConnected(false);
      setConnectionError(errorMessage(error));
    } finally {
      epoch.current += 1;
      busy.current = false;
      if (mounted.current) setPending('');
    }
    return succeeded;
  }, [accept, announce]);

  return { data, connected, lastSync, connectionError, actionError, notice, pending, refresh, mutate, announce, dismissNotice };
}
