import React from 'react';
import { Link } from 'react-router-dom';
import { AlertOctagon, ArrowRight } from 'lucide-react';

export function EarlyWarningBanner({ alerts = [], thresholdMonths = 6 }) {
  if (!alerts.length) return null;

  return (
    <div className="alert-banner" role="alert">
      <div className="alert-banner-header">
        <AlertOctagon size={20} color="#dc2626" />
        <span>
          Early Warning Alert: {alerts.length} project
          {alerts.length > 1 ? 's exceed' : ' exceeds'} the {thresholdMonths}-month
          predicted delay threshold
        </span>
      </div>
      <div className="alert-pills">
        {alerts.map((item) => (
          <Link
            key={item.project_id}
            to={`/projects/${item.project_id}`}
            className="alert-pill"
          >
            <span>{item.project_name}</span>
            <strong>+{item.predicted_delay_months} mo</strong>
            <span style={{ color: '#64748b', fontWeight: 500 }}>
              ({item.top_driver})
            </span>
            <ArrowRight size={13} />
          </Link>
        ))}
      </div>
    </div>
  );
}
