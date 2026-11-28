import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

const RISK_COLORS = {
  High: '#dc2626',
  Medium: '#d97706',
  Low: '#059669',
};

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function CorridorMap({
  projects = [],
  draftCorridor = null,
  height = 420,
  interactivePick = false,
  pickTarget = 'start',
  onPickPoint = null,
  onSelectProject = null,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerGroupRef = useRef(null);
  const onPickRef = useRef(onPickPoint);
  const pickTargetRef = useRef(pickTarget);

  onPickRef.current = onPickPoint;
  pickTargetRef.current = pickTarget;

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [21.1458, 79.0882], // Geographic center of India
      zoom: 5,
      scrollWheelZoom: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map);

    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerGroupRef.current = group;

    return () => {
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const handleClick = (e) => {
      if (interactivePick && onPickRef.current) {
        onPickRef.current({
          lat: Number(e.latlng.lat.toFixed(4)),
          lng: Number(e.latlng.lng.toFixed(4)),
          target: pickTargetRef.current,
        });
      }
    };

    map.on('click', handleClick);
    return () => {
      map.off('click', handleClick);
    };
  }, [interactivePick]);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;

    group.clearLayers();
    const bounds = [];

    const items = [...projects];
    if (
      draftCorridor &&
      draftCorridor.latitude != null &&
      draftCorridor.longitude != null &&
      !Number.isNaN(Number(draftCorridor.latitude)) &&
      !Number.isNaN(Number(draftCorridor.longitude))
    ) {
      items.push({ ...draftCorridor, _isDraft: true });
    }

    items.forEach((proj) => {
      const startLat = Number(proj.latitude);
      const startLon = Number(proj.longitude);
      if (Number.isNaN(startLat) || Number.isNaN(startLon)) return;

      const endLat =
        proj.end_latitude !== null && proj.end_latitude !== undefined && proj.end_latitude !== ''
          ? Number(proj.end_latitude)
          : null;
      const endLon =
        proj.end_longitude !== null && proj.end_longitude !== undefined && proj.end_longitude !== ''
          ? Number(proj.end_longitude)
          : null;

      const riskLevel = proj.latest_prediction?.risk_level;
      const color = proj._isDraft ? '#2563eb' : RISK_COLORS[riskLevel] || '#2563eb';
      const delayText = proj.latest_prediction
        ? `${proj.latest_prediction.predicted_delay_months} mo (${riskLevel})`
        : proj._isDraft
        ? 'Proposed Alignment Preview'
        : 'Pending prediction';

      bounds.push([startLat, startLon]);

      if (endLat !== null && endLon !== null && !Number.isNaN(endLat) && !Number.isNaN(endLon)) {
        bounds.push([endLat, endLon]);
        const line = L.polyline(
          [
            [startLat, startLon],
            [endLat, endLon],
          ],
          {
            color,
            weight: 4,
            opacity: 0.9,
            dashArray: proj._isDraft ? '6 6' : undefined,
          }
        ).addTo(group);

        const endMarker = L.circleMarker([endLat, endLon], {
          radius: 6,
          color,
          weight: 2.5,
          fillColor: '#ffffff',
          fillOpacity: 1,
        }).addTo(group);

        if (!proj._isDraft) {
          line.on('click', () => onSelectProject && onSelectProject(proj));
          endMarker.bindTooltip(
            `End: ${escapeHtml(proj.corridor_end_location || proj.project_name)}`
          );
        }
      }

      const startMarker = L.circleMarker([startLat, startLon], {
        radius: 8,
        color: '#ffffff',
        weight: 2,
        fillColor: color,
        fillOpacity: 0.95,
      }).addTo(group);

      const popupHtml = `
        <div style="min-width:200px;font-family:Inter,sans-serif;">
          <div style="font-weight:700;font-size:13px;color:#0f172a;margin-bottom:3px;">
            ${escapeHtml(proj.project_name || 'Proposed Corridor')}
          </div>
          <div style="font-size:12px;color:#475569;margin-bottom:4px;">
            ${escapeHtml(proj.state_or_district || '')} ${
        proj.corridor_length_km ? `· ${escapeHtml(proj.corridor_length_km)} km` : ''
      }
          </div>
          ${
            proj.corridor_start_location || proj.corridor_end_location
              ? `<div style="font-size:11px;color:#64748b;margin-bottom:4px;">
                  ${escapeHtml(proj.corridor_start_location || 'Start')} &rarr; ${escapeHtml(
                  proj.corridor_end_location || 'End'
                )}
                 </div>`
              : ''
          }
          <div style="font-size:12px;font-weight:700;color:${color};">
            ${escapeHtml(delayText)}
          </div>
        </div>
      `;

      startMarker.bindPopup(popupHtml);
      if (!proj._isDraft && onSelectProject) {
        startMarker.on('click', () => onSelectProject(proj));
      }
    });

    if (bounds.length === 1) {
      map.setView(bounds[0], 10);
    } else if (bounds.length > 1) {
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 12 });
    }
  }, [projects, draftCorridor, onSelectProject]);

  return (
    <div style={{ position: 'relative' }}>
      <div
        ref={containerRef}
        style={{
          height,
          width: '100%',
          borderRadius: 10,
          border: '1px solid #e2e8f0',
          zIndex: 1,
          cursor: interactivePick ? 'crosshair' : 'grab',
        }}
      />
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: 14,
          marginTop: 10,
          fontSize: '0.78rem',
          color: '#475569',
          alignItems: 'center',
        }}
      >
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
          <span style={{ width: 10, height: 10, borderRadius: '50%', background: '#dc2626', display: 'inline-block' }} />
          High Risk (&gt;6 mo)
        </span>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
          <span style={{ width: 10, height: 10, borderRadius: '50%', background: '#d97706', display: 'inline-block' }} />
          Medium Risk (3–6 mo)
        </span>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
          <span style={{ width: 10, height: 10, borderRadius: '50%', background: '#059669', display: 'inline-block' }} />
          Low Risk (&lt;3 mo)
        </span>
        <span style={{ color: '#64748b' }}>
          ● Start Point &nbsp;—&nbsp; ○ End Point
        </span>
      </div>
    </div>
  );
}
