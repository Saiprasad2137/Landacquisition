import React from 'react';
import { AlertTriangle, CheckCircle2, Clock } from 'lucide-react';

export function RiskBadge({ level }) {
  if (level === 'High') {
    return (
      <span className="badge badge-high">
        <AlertTriangle size={12} /> High Risk
      </span>
    );
  }
  if (level === 'Medium') {
    return (
      <span className="badge badge-medium">
        <Clock size={12} /> Medium Risk
      </span>
    );
  }
  return (
    <span className="badge badge-low">
      <CheckCircle2 size={12} /> Low Risk
    </span>
  );
}
