import { FiExternalLink } from "react-icons/fi";

export default function QuickAccessItem({ label, icon }) {
  return (
    <div className="row quick-row">
      <span className="quick-label">
        <span className="quickaccess-icon">{icon}</span>
        {label}
      </span>
      <FiExternalLink className="external-icon" />
    </div>
  );
}
