import abc
import sys
from typing import Any, Callable, Iterator, NamedTuple, Optional, TYPE_CHECKING
import traceback

from DSL.dsl_utils import DSLConfiguration, EnsembleInstance
from base_classes.components import Component
from base_classes.ensembles import ResolvedEnsemble

if TYPE_CHECKING:
    from DSL.constraints.constraint import UserConstraint


class AssignedGroup(NamedTuple):
    """Group assigned to a component, together with the assignment (method) in which it was assigned."""
    assignment: str | None
    group_id: str


class AssignmentError(Exception):

    assignment: str | None = None  # name of the assignment method that caused the error, if any

    def __init__(self, message: str):
        if self.__class__ is AssignmentError:
            raise TypeError("AssignmentError is an abstract class and cannot be instantiated directly.")
        super().__init__(message)

    @property
    def message(self):
        if self.assignment:
            return f"In '{self.assignment}': {self.args[0]}"
        return self.args[0]


class ComponentAlreadyAssignedError(AssignmentError):
    def __init__(self, component: Component):
        self.component = component
        super().__init__(f"Component assigned into multiple groups: {component}")


class InvalidGroupError(AssignmentError):
    def __init__(self, group_id):
        self.group_id = group_id
        super().__init__(f"Invalid group: {group_id}")


class UnknownComponentError(AssignmentError):
    def __init__(self, component_id: str):
        super().__init__(f"Unknown component: {component_id}")


class MissingAssignmentError(AssignmentError):
    def __init__(self, component: Component):
        self.component = component
        super().__init__(f"Missing assignment for: {component}")


class UserConstraintError(AssignmentError):
    def __init__(self, message: str, constraint_name: str | None = None, step: int | None = None):
        self.constraint_name = constraint_name
        self.step = step
        super().__init__(message)


class InvalidAssignmentError(AssignmentError):
    pass


class Simulation(abc.ABC):

    def __init__(self, adapt: Callable[["Simulation", int], None], config: dict):
        self.config = config
        self.adapt = adapt
        self.components: list[Component] = []
        self.beyond_control_components: list[Component] = []

        self.visualizer = None
        self.stats = None

        self.current_assignment: str | None = None  # name of the assignment method currently being executed, if any
        self.assignments: dict[Component, AssignedGroup] = {}
        self.assignment_errors: list[AssignmentError] = []
        self.user_constraints_enabled = True  # can be disabled, e.g., when arranging the initial state of a test
        self._initial_constraint_errors: list[UserConstraintError] = []  # violations found in the initial state
        self.steps: int = config["steps"]
        self.step: Optional[int] = None
        self.adapt_every = self.config.get("adaptation_params", {}).get("adapt_every", 1)

        self.dsl_config = DSLConfiguration(config.get("adaptation_params", {}).get("prompt_template_params", {}))

        self.assignment_constraints = {
            assignment_name: list(self.dsl_config.load_constraints(self, assignment_name))
            for assignment_name in self.dsl_config.load_assignment_names()
        }
        self.global_constraints = list(self.dsl_config.load_constraints(self, None))

    def run_simulation(self, steps=None):
        simulation_steps: int = steps if steps is not None else self.steps  # type: ignore
        self.reset_assignments()
        self.start_user_constraints(simulation_steps)
        for step in range(1, simulation_steps + 1):
            print(f"Step: {step}")
            self.step = step

            self.simulation_step(step)

            if self.stats:
                self.stats.write_row(step)
            if self.visualizer:
                self.visualizer.drawComponents(step)

            if self.should_stop():
                break
        self.reset_assignments()
        self.check_user_constraints_end()

    def simulation_step(self, step):
        self.reset_assignments()
        if self.should_adapt(step):
            try:
                self.adapt(self, step)
            except Exception as e:
                self.adapt_exception_handler(e)
        self.check_user_constraints()
        self._apply_assignments()

        self.actuate_components()

    def actuate_components(self):
        for component in self.components + self.beyond_control_components:
            component.actuate()

    def should_stop(self):
        """Simulation should stop."""
        return False

    def should_adapt(self, step) -> bool:
        """Adaptation should be performed at this step. Set to False, for example, when there are no adaptable components left."""
        return (step - 1) % self.adapt_every == 0

    def assignment_error_handler(self, error: AssignmentError):
        """Called in `_apply_assignments` (i.e., if there are errors in the final assignments) for each of `self.assignment_errors`."""
        print("Error in final assignment:", error.message)
        print(error.message, file=sys.stderr)

    def assignment_errors_handler(self, errors: list[AssignmentError]):
        """Called in `_apply_assignments` (i.e., if there are errors in the final assignments) once with the list of all errors (`self.assignment_errors`)."""
        pass

    def adapt_exception_handler(self, error: Exception):
        """Called if there is an exception in the `adapt` method."""
        print("Exception in adapt:", error)
        print(traceback.format_exc(), file=sys.stderr)

    def add_visualizer(self, visualizer):
        self.visualizer = visualizer

    def add_stats(self, stats):
        self.stats = stats

    def get_globals(self) -> dict[str, Any]:
        """Returns the classes and global functions as a dictionary that can be used in `eval`."""
        return {
            "environment": self,
        }

    def assign_group(self, component: Component, group_id: str) -> AssignmentError | None:
        try:
            if component not in self.components:
                raise UnknownComponentError(str(component))
            self._check_group(component, group_id, self.current_assignment)
            self.assignments[component] = AssignedGroup(self.current_assignment, group_id)
            return None
        except AssignmentError as error:
            self.append_assignment_error(error)
            return error

    def append_assignment_error(self, error):
        print("Before retry:", error.message)
        error.assignment = self.current_assignment
        self.assignment_errors.append(error)

    @abc.abstractmethod
    def _check_group(self, component: Component, group_id: str, assignment: str | None):
        """Checks whether a component can be assigned to a group (in the given assignment method, None if not known). Should throw an error if the assignment is invalid."""
        pass

    def _apply_assignments(self):
        """Apply the group assignments (self.assignments)."""
        self.assignment_errors_handler(self.assignment_errors)
        for error in self.assignment_errors:
            self.assignment_error_handler(error)

        for component, (assignment, group_id) in self.assignments.items():
            self._assign_group(component, group_id, assignment)

    def check_missing_assignments(self, components_to_be_assigned):
        for component in components_to_be_assigned:
            if component not in self.assignments:
                self.append_assignment_error(MissingAssignmentError(component))

    def _user_constraint_groups(self) -> Iterator[tuple[list["UserConstraint"], list[Component], list[ResolvedEnsemble]]]:
        """Yields the constraints together with the components and ensembles they see (per assignment, then global)."""
        # per assignment constraints
        for assignment_name, constraints in self.assignment_constraints.items():
            components = self.dsl_config.load_components_for_assignment(self, assignment_name)
            all_components = list(components.values()) + self.beyond_control_components
            ensemble_instances = self.dsl_config.load_ensemble_instances_for_assignment(self, assignment_name)
            yield constraints, all_components, self._resolve_ensembles(ensemble_instances)

        # global constraints: all the components, also those that are not passed to any assignment
        # (e.g., the drones that ran out of battery)
        all_components = list(self.components) + self.beyond_control_components
        ensemble_instances = self.dsl_config.load_ensemble_instances_for_all_assignments(self)
        yield self.global_constraints, all_components, self._resolve_ensembles(ensemble_instances)

    def start_user_constraints(self, trace_length: int):
        """Start monitoring the user constraints for a new run (the current state is the initial state, without assignments)."""
        self._initial_constraint_errors = []
        if not self.user_constraints_enabled:
            return
        for constraints, components, resolved_ensembles in self._user_constraint_groups():
            for constraint in constraints:
                for step, reason in constraint.start(self, trace_length, components, resolved_ensembles):
                    self._initial_constraint_errors.append(UserConstraintError(reason, constraint.name, step))

    def check_user_constraints(self):
        if not self.user_constraints_enabled:
            return
        # violations in the initial state are reported together with the first step
        self.assignment_errors.extend(self._initial_constraint_errors)
        self._initial_constraint_errors = []

        for constraints, components, resolved_ensembles in self._user_constraint_groups():
            for constraint in constraints:
                for step, reason in constraint.check(self, components, resolved_ensembles):
                    self.assignment_errors.append(UserConstraintError(reason, constraint.name, step))

    def check_user_constraints_end(self):
        if not self.user_constraints_enabled:
            return
        # the final state after the last step (the assignments are reset, i.e., all ensembles are empty)
        for constraints, components, resolved_ensembles in self._user_constraint_groups():
            for constraint in constraints:
                for step, reason in constraint.check_end(self, components, resolved_ensembles):
                    self.assignment_errors.append(UserConstraintError(reason, constraint.name, step))

        # print all errors
        if len(self.assignment_errors) > 0:
            print("Constraint violations after simulation end:", file=sys.stderr)
            for error in self.assignment_errors:
                print(error.message, file=sys.stderr)

    def _resolve_ensembles(self, ensemble_instances: list[EnsembleInstance]):
        resolved_ensembles = []
        # load members for each ensemble (the group name is unique only within an assignment)
        for ensemble_instance in ensemble_instances:
            members = [
                component for component, (assignment, group_id) in self.assignments.items()
                if group_id == ensemble_instance.name
                and (ensemble_instance.assignment is None or assignment is None or assignment == ensemble_instance.assignment)
            ]
            resolved_ensembles.append(ResolvedEnsemble(ensemble_instance, members))
        return resolved_ensembles

    @abc.abstractmethod
    def _assign_group(self, component: Component, group_id: str, assignment: str | None):
        pass

    def reset_assignments(self):
        self.assignments = {}
        self.assignment_errors = []
