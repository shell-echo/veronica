/**
 * Enforced watermark media & iframe containment attribute resolver (P2-10).
 *
 * Shared by `ProViewers.tsx` and `IsolatedPreview.tsx` so enforced watermark mode
 * deterministically disables native fullscreen/PiP/download bypasses and enables
 * controlled playback UI.
 */

export interface WatermarkMediaContainment {
  videoControls: boolean;
  videoControlsList: string | undefined;
  disablePictureInPicture: boolean | undefined;
  showControlledVideoBar: boolean;
  officeClipboardIframeAllow: string;
  officePlainIframeAllow: string;
  isolatedIframeAllow: string | undefined;
}

export function resolveWatermarkMediaContainment(enforcedWatermark: boolean): WatermarkMediaContainment {
  if (enforcedWatermark) {
    return {
      videoControls: false,
      videoControlsList: 'nodownload nofullscreen',
      disablePictureInPicture: true,
      showControlledVideoBar: true,
      officeClipboardIframeAllow: "fullscreen 'none'; clipboard-read; clipboard-write",
      officePlainIframeAllow: "fullscreen 'none'",
      isolatedIframeAllow: "fullscreen 'none'",
    };
  }
  return {
    videoControls: true,
    videoControlsList: undefined,
    disablePictureInPicture: undefined,
    showControlledVideoBar: false,
    officeClipboardIframeAllow: 'fullscreen; clipboard-read; clipboard-write',
    officePlainIframeAllow: 'fullscreen',
    isolatedIframeAllow: undefined,
  };
}
