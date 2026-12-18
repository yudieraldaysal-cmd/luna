import { useEffect, useRef } from "react";

interface Props {
  analyser: AnalyserNode | null;
  active: boolean;
  color?: string;
}

export function Waveform({ analyser, active, color }: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let frame = 0;
    const data = new Uint8Array(analyser?.frequencyBinCount ?? 128);

    const draw = () => {
      frame = requestAnimationFrame(draw);
      const { width, height } = canvas;
      ctx.clearRect(0, 0, width, height);

      const cssAccent = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim();
      const stroke = color ?? (cssAccent || "#8b7cf6");
      const bars = 48;
      const barWidth = width / bars - 2;

      if (!active || !analyser) {
        ctx.fillStyle = stroke;
        ctx.globalAlpha = 0.18;
        for (let i = 0; i < bars; i++) {
          const h = 3;
          ctx.fillRect(i * (barWidth + 2), (height - h) / 2, barWidth, h);
        }
        ctx.globalAlpha = 1;
        return;
      }

      analyser.getByteFrequencyData(data);
      const step = Math.floor(data.length / bars) || 1;

      for (let i = 0; i < bars; i++) {
        let sum = 0;
        for (let j = 0; j < step; j++) sum += data[i * step + j] ?? 0;
        const value = sum / step / 255;
        const h = Math.max(3, value * height * 0.9);
        ctx.fillStyle = stroke;
        ctx.globalAlpha = 0.45 + value * 0.55;
        ctx.fillRect(i * (barWidth + 2), (height - h) / 2, barWidth, h);
      }
      ctx.globalAlpha = 1;
    };

    draw();
    return () => cancelAnimationFrame(frame);
  }, [analyser, active, color]);

  return <canvas ref={canvasRef} className="waveform" width={420} height={44} />;
}
