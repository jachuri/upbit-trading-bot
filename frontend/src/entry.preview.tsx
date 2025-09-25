/*
 * WHAT IS THIS FILE?
 *
 * It's the entry point for `npm run preview`.
 * This is a Vite SSR entry point.
 * Feel free to modify this file, add to it, or remove it.
 *
 * Note: If you modify this file, you will need to restart the development server.
 */
import {
  createQwikCity,
  type PlatformNode,
} from "@builder.io/qwik-city/middleware/node";
import qwikCityPlan from "@qwik-city-plan";
import { manifest } from "@qwik-client-manifest";
import render from "./entry.ssr";

declare global {
  interface QwikCityPlatform extends PlatformNode {}
}

const { router, notFound } = createQwikCity({
  render,
  qwikCityPlan,
  manifest,
});

export { router, notFound };