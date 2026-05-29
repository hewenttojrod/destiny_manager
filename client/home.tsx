/**
 * module_template module home/landing page.
 * Currently displays a simple welcome message.
 * Can be expanded with module overview, statistics, or quick actions.
 */
import FormBody from "@templates/form-body";

export default function ModuleTemplateHome() {
  return (
    <FormBody title="Module Template">
      <p className="body-text">
        Test text
      </p>
    </FormBody>
  );
}
