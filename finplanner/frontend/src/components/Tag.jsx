export default function Tag({ children, className }) {
  const isSupplier = children === "Supplier";
  return <span className={`tag ${isSupplier ? "tag-dark" : ""} ${className || ""}`}>{children}</span>;
}