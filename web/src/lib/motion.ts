import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Lenis from "lenis";
import { useEffect } from "react";
import { prefersReducedMotion } from "./player";

gsap.registerPlugin(ScrollTrigger);

let lenis: Lenis | null = null;

/** Offsets below the sticky bars come from each target's scroll-margin-top. */
export function goTo(id: string) {
  const target = document.getElementById(id);
  if (!target) return;
  if (lenis) lenis.scrollTo(target);
  else target.scrollIntoView();
}

/** Smooth scrolling and one-time section reveals, both off for reduced motion. */
export function useMotion(ready: boolean) {
  useEffect(() => {
    if (!ready || prefersReducedMotion()) return;
    lenis = new Lenis({ anchors: true });
    lenis.on("scroll", ScrollTrigger.update);
    const tick = (time: number) => lenis?.raf(time * 1000);
    gsap.ticker.add(tick);
    const context = gsap.context(() => {
      for (const element of gsap.utils.toArray<HTMLElement>(".reveal")) {
        gsap.from(element, {
          y: 16,
          opacity: 0,
          duration: 0.5,
          ease: "power3.out",
          scrollTrigger: { trigger: element, start: "top 90%", once: true },
        });
      }
    });
    // Sections change height as runs play, so trigger positions are refreshed.
    const resize = new ResizeObserver(() => ScrollTrigger.refresh());
    resize.observe(document.body);
    return () => {
      resize.disconnect();
      context.revert();
      gsap.ticker.remove(tick);
      lenis?.destroy();
      lenis = null;
    };
  }, [ready]);
}
