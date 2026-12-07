import { TAG_STYLES } from "../data/mockData";

export default function Tag({ children }) {
  return (
    <span className={`tag ${TAG_STYLES[children] || ""}`}>{children}</span>
  );
}
