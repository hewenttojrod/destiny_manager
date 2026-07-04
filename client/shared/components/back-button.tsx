/**
 * BackButton component.
 * Reusable back navigation button.
 */

import { useNavigate } from "react-router-dom";
import { CLASSES } from "../constants";

type BackButtonProps = {
  label?: string;
  to?: string;
};

export default function BackButton({
  label = "← Back",
  to,
}: BackButtonProps) {
  const navigate = useNavigate();

  const handleClick = () => {
    if (to) {
      navigate(to);
    } else {
      navigate(-1);
    }
  };

  return (
    <button
      onClick={handleClick}
      className={CLASSES.btnSecondary}
    >
      {label}
    </button>
  );
}
