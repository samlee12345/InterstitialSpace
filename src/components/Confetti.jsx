// Confetti (round 38): a one-off Lottie burst after someone finishes something
// worth celebrating (an experience, a redesign, a new space, a contest entry…).
// Call celebrate() just before navigating; <ConfettiLayer /> lives in the Shell,
// so it survives the route change. The player and the animation are loaded
// only the first time confetti plays. Nothing plays when the person has asked
// for reduced motion.
import { useEffect, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useDemo } from '../state/DemoContext.jsx';

const EVENT = 'respace:confetti';

export function celebrate() {
  if (typeof window !== 'undefined') window.dispatchEvent(new CustomEvent(EVENT));
}

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

export function ConfettiLayer() {
  const box = useRef(null);
  const anim = useRef(null);
  const [burst, setBurst] = useState(0);
  const { state, user, dispatch } = useDemo();
  const loc = useLocation();

  useEffect(() => {
    const on = () => {
      window.__confetti = (window.__confetti || 0) + 1;   // read by the tests
      if (!reducedMotion()) setBurst((n) => n + 1);
    };
    window.addEventListener(EVENT, on);
    return () => window.removeEventListener(EVENT, on);
  }, []);

  useEffect(() => {
    if (!burst) return undefined;
    let cancelled = false;
    Promise.all([import('lottie-web/build/player/lottie_light'), import('../assets/confetti.json')]).then(([lottie, data]) => {
      if (cancelled || !box.current) return;
      anim.current?.destroy();
      const a = (lottie.default || lottie).loadAnimation({
        container: box.current,
        renderer: 'svg',
        loop: false,
        autoplay: true,
        animationData: data.default || data,
        rendererSettings: { preserveAspectRatio: 'xMidYMid slice' },
      });
      anim.current = a;
      a.addEventListener('complete', () => { a.destroy(); if (anim.current === a) { anim.current = null; setBurst(0); } });
    });
    return () => { cancelled = true; };
  }, [burst]);

  useEffect(() => () => anim.current?.destroy(), []);

  // A contest winner gets confetti the next time they land on the home page.
  const win = user && (state.winCelebrations || []).find((w) => w.userId === user.id);
  useEffect(() => {
    if (win && loc.pathname === '/') {
      celebrate();
      dispatch({ type: 'WIN_SEEN', userId: user.id });
    }
  }, [win, loc.pathname]); // eslint-disable-line react-hooks/exhaustive-deps

  return <div ref={box} className="confetti-layer" aria-hidden="true" data-playing={burst ? 'true' : undefined} hidden={!burst} />;
}
