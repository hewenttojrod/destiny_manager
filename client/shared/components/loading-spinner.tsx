/**
 * LoadingSpinner component.
 * Centered loading spinner for page-level loading states.
 */

import FormBody from "@templates/form-body";
import { CLASSES } from "../constants";

type LoadingSpinnerProps = {
  title?: string;
};

export default function LoadingSpinner({ title = "Loading…" }: LoadingSpinnerProps) {
  return (
    <FormBody title={title}>
      <div className="flex items-center justify-center py-12">
        <div className={CLASSES.loadingSpinner} />
      </div>
    </FormBody>
  );
}
