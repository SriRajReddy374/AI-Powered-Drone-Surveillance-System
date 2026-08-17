'use client'

import React, { useEffect, useRef } from 'react'

// Self-contained animated tactical HUD background
// Replaces external Spline dependency with zero network calls
export function SplineScene({ scene, className }: { scene?: string; className?: string }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d')!;

    let animId: number;
    let angle = 0;
    let tick = 0;

    const resize = () => {
      canvas.width = canvas.offsetWidth;
      canvas.height = canvas.offsetHeight;
    };
    resize();
    window.addEventListener('resize', resize);

    // Floating data nodes
    const nodes = Array.from({ length: 18 }, () => ({
      x: Math.random(),
      y: Math.random(),
      vx: (Math.random() - 0.5) * 0.0003,
      vy: (Math.random() - 0.5) * 0.0003,
      size: Math.random() * 2 + 1,
      label: [
        'ALT:' + (Math.random() * 500 | 0) + 'm',
        'LAT:' + (Math.random() * 90).toFixed(4),
        'LON:' + (Math.random() * 180).toFixed(4),
        'SPD:' + (Math.random() * 80 | 0) + 'kn',
        'TGT:LOCK',
        'SIG:OK',
        'RSSI:-' + (Math.random() * 40 + 60 | 0),
        'DRONE_' + (Math.random() * 9 | 0),
      ][Math.floor(Math.random() * 8)],
    }));

    const draw = () => {
      const W = canvas.width;
      const H = canvas.height;
      if (!W || !H) { animId = requestAnimationFrame(draw); return; }

      ctx.clearRect(0, 0, W, H);

      // ── Grid ──
      const gridSize = 60;
      ctx.strokeStyle = 'rgba(0,255,150,0.06)';
      ctx.lineWidth = 1;
      for (let x = 0; x < W; x += gridSize) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
      }
      for (let y = 0; y < H; y += gridSize) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
      }

      // ── Radar sweep (top-right corner) ──
      const rx = W * 0.82, ry = H * 0.28, r = Math.min(W, H) * 0.14;
      // Radar rings
      for (let i = 1; i <= 3; i++) {
        ctx.beginPath();
        ctx.arc(rx, ry, r * i / 3, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(0,255,150,${0.12 - i * 0.025})`;
        ctx.lineWidth = 1;
        ctx.stroke();
      }
      // Crosshair
      ctx.strokeStyle = 'rgba(0,255,150,0.15)';
      ctx.beginPath(); ctx.moveTo(rx - r, ry); ctx.lineTo(rx + r, ry); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(rx, ry - r); ctx.lineTo(rx, ry + r); ctx.stroke();
      // Sweep
      const sweepGrad = ctx.createConicalGradient
        ? null // not standard
        : null;
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(rx, ry);
      ctx.arc(rx, ry, r, angle - Math.PI * 0.45, angle);
      ctx.closePath();
      ctx.fillStyle = 'rgba(0,255,130,0.08)';
      ctx.fill();
      ctx.restore();
      // Sweep line
      ctx.save();
      ctx.strokeStyle = 'rgba(0,255,150,0.7)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(rx, ry);
      ctx.lineTo(rx + Math.cos(angle) * r, ry + Math.sin(angle) * r);
      ctx.stroke();
      ctx.restore();
      // Blip
      const blipAngle = angle * 0.7 + 1.2;
      const blipDist = r * 0.55;
      const bx = rx + Math.cos(blipAngle) * blipDist;
      const by = ry + Math.sin(blipAngle) * blipDist;
      const blipAlpha = 0.4 + 0.3 * Math.sin(tick * 0.08);
      ctx.beginPath();
      ctx.arc(bx, by, 3, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(0,255,100,${blipAlpha})`;
      ctx.fill();

      // ── Floating nodes ──
      nodes.forEach(n => {
        n.x = (n.x + n.vx + 1) % 1;
        n.y = (n.y + n.vy + 1) % 1;
        const px = n.x * W, py = n.y * H;
        ctx.beginPath();
        ctx.arc(px, py, n.size, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(0,255,150,0.35)';
        ctx.fill();
        if (n.size > 2) {
          ctx.font = '9px monospace';
          ctx.fillStyle = 'rgba(0,255,150,0.45)';
          ctx.fillText(n.label, px + 6, py + 3);
        }
      });

      // ── Targeting reticle (center-left) ──
      const tx = W * 0.18, ty = H * 0.5, tr = 40;
      const pulse = 0.6 + 0.4 * Math.sin(tick * 0.04);
      ctx.strokeStyle = `rgba(0,255,150,${pulse * 0.5})`;
      ctx.lineWidth = 1;
      // Corner brackets
      const brk = 12;
      [[tx-tr,ty-tr],[tx+tr,ty-tr],[tx+tr,ty+tr],[tx-tr,ty+tr]].forEach(([cx,cy],i) => {
        ctx.beginPath();
        if (i===0) { ctx.moveTo(cx+brk,cy); ctx.lineTo(cx,cy); ctx.lineTo(cx,cy+brk); }
        if (i===1) { ctx.moveTo(cx-brk,cy); ctx.lineTo(cx,cy); ctx.lineTo(cx,cy+brk); }
        if (i===2) { ctx.moveTo(cx-brk,cy); ctx.lineTo(cx,cy); ctx.lineTo(cx,cy-brk); }
        if (i===3) { ctx.moveTo(cx+brk,cy); ctx.lineTo(cx,cy); ctx.lineTo(cx,cy-brk); }
        ctx.stroke();
      });
      // Center dot
      ctx.beginPath();
      ctx.arc(tx, ty, 2, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(0,255,150,${pulse})`;
      ctx.fill();
      // Label
      ctx.font = '9px monospace';
      ctx.fillStyle = `rgba(0,255,150,${pulse * 0.7})`;
      ctx.fillText('TGT:ACQUIRED', tx - 40, ty + tr + 14);

      // ── Scan line ──
      const scanY = (H * ((tick * 0.5) % 100) / 100);
      const scanGrad = ctx.createLinearGradient(0, scanY - 6, 0, scanY + 2);
      scanGrad.addColorStop(0, 'rgba(0,255,150,0)');
      scanGrad.addColorStop(1, 'rgba(0,255,150,0.04)');
      ctx.fillStyle = scanGrad;
      ctx.fillRect(0, scanY - 6, W, 8);

      angle += 0.015;
      tick++;
      animId = requestAnimationFrame(draw);
    };

    draw();
    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener('resize', resize);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className={className}
      style={{ width: '100%', height: '100%', display: 'block' }}
    />
  );
}
