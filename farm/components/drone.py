import math
from enum import StrEnum
from typing import Optional, TYPE_CHECKING

from base_classes.components2d import MovingComponent2D, Point2D
from farm.components.charger import Charger
from farm.components.field import Field

if TYPE_CHECKING:
    from farm.simulation import SmartFarmSimulation


class DroneState(StrEnum):
    IDLE = "idle"
    CHARGING = "charging"
    PROTECTING = "protecting"
    MOVING_TO_CHARGER = "moving_to_charger"
    MOVING_TO_FIELD = "moving_to_field"
    TERMINATED = "terminated"

    @classmethod
    def get_index(cls, state):
        return list(cls).index(state)

    def __str__(self):
        return self.name

    def __repr__(self):
        return f'"{self.value}"'


class Drone(MovingComponent2D):

    # type hint
    simulation: "SmartFarmSimulation"

    Speed = 2
    Radius = 6
    MovingEnergyConsumption = 0.01
    HoveringEnergyConsumption = 0.007
    IdleEnergyConsumption = 0

    def __init__(self, simulation, location, autoCharge):
        super().__init__(simulation, location, Drone.Speed)
        self.autoCharge = autoCharge
        self.battery = 1
        self.state = DroneState.IDLE
        self.target: Optional[Field | Charger] = None
        self.targetLocation = None

    def actuate(self):
        if self.state == DroneState.TERMINATED:  # no action
            return
        if self.autoCharge and self.energyToFlyToCharger(includeSafetyMargin=True) >= self.battery:
            self.assignTarget(self.simulation.charger)

        # fly towards the assigned target
        if self.targetLocation is not None:
            self.flyTowardsTarget()

        if self.state == DroneState.IDLE:
            self.consumeBattery(Drone.IdleEnergyConsumption)

        self.checkBattery()

    def assignTarget(self, target: Optional[Field | Charger]):
        if self.state == DroneState.TERMINATED:  # a drone that ran out of battery cannot be revived
            return
        if self.target == target:
            print(f"Assigning same target to {repr(self)}: {target}")
            return

        print(f"Assigning new target to {repr(self)}: {target}")
        self.unassignPreviousTarget()
        self.target = target
        if target is not None:
            if isinstance(self.target, Charger):
                self.targetLocation = target.location
                self.state = DroneState.MOVING_TO_CHARGER
            elif isinstance(self.target, Field):
                self.state = DroneState.MOVING_TO_FIELD
                self.target.arrivingDrones.add(self)
                self.targetLocation = target.assignNextPlace(self)
        else:
            self.targetLocation = None
            self.state = DroneState.IDLE

    def unassignPreviousTarget(self):
        if self.target is None:
            return
        if isinstance(self.target, Field):
            self.target.protectingDrones.discard(self)
            self.target.arrivingDrones.discard(self)
            self.target.unassignDrone(self)
        if isinstance(self.target, Charger):
            self.target.chargingDrones.discard(self)

    def checkBattery(self):
        if self.battery <= 0:
            self.battery = 0
            self.state = DroneState.TERMINATED
            self.unassignPreviousTarget()

    def flyTowardsTarget(self):
        if self.move(self.targetLocation):
            self.targetReached()

    def targetReached(self):
        self.targetLocation = None
        if isinstance(self.target, Charger):
            self.startCharging()
        elif isinstance(self.target, Field):
            self.startProtecting()

    def startProtecting(self):
        self.targetLocation = self.target.assignNextPlace(self)
        self.target.protectingDrones.add(self)
        self.target.arrivingDrones.discard(self)
        self.state = DroneState.PROTECTING

    def startCharging(self):
        self.target.chargingDrones.add(self)
        self.state = DroneState.CHARGING

    def move(self, target=None):
        """It moves the drone by using the MovingComponent2D.move method, with addition of decreasing the battery in moving consumption rate."""
        if not self.simulation.config.get("patrolling", False) and self.state == DroneState.PROTECTING:
            self.consumeBattery(Drone.HoveringEnergyConsumption)
        else:
            self.adjustSpeed()
            self.consumeBattery(Drone.MovingEnergyConsumption)
        return super().move(self.targetLocation)

    def adjustSpeed(self):
        """Slow down if another drone is in front of this one when patrolling."""
        self.speed = Drone.Speed
        if self.state != DroneState.PROTECTING:
            return

        for drone in self.target.protectingDrones:
            if drone == self:
                continue
            if self.location.distance(drone.location) < Drone.Radius * 1.5:  # nearby drone
                myTargetDirection = self.targetLocation - self.location
                droneDirection = drone.location - self.location
                dotProductToDrone = myTargetDirection[0] * droneDirection[0] + myTargetDirection[1] * droneDirection[1]
                if dotProductToDrone > 0:  # other drone is in front of this one
                    droneTargetDirection = drone.targetLocation - self.location
                    dotProductTargets = myTargetDirection[0] * droneTargetDirection[0] + myTargetDirection[1] * droneTargetDirection[1]
                    if dotProductTargets >= 0:  # drones are headed in similar directions (not opposite each other)
                        # slow down
                        self.speed = Drone.Speed * 0.5
                        return

    def consumeBattery(self, batteryConsumptionRate):
        self.battery -= batteryConsumptionRate

    def protectsPoint(self, point: Point2D) -> bool:
        """Returns true if the point is protected by this drone."""
        if self.state in (DroneState.IDLE, DroneState.TERMINATED, DroneState.CHARGING):
            return False
        return self.location.distance(point) <= Drone.Radius

    def __repr__(self):
        return f"{self.id}({str(self.state)}, bat={self.battery:.3f})"

    def __str__(self):
        return self.id

    def energyToFlyToCharger(self, includeSafetyMargin=True) -> float:
        distance = self.location.distance(self.simulation.charger.location)
        time = distance / self.speed
        safetyMargin = self.simulation.config.get("autoChargeSafetyMargin", 0) if includeSafetyMargin else 0
        return Drone.MovingEnergyConsumption * time + safetyMargin

    @property
    def energy_to_charger(self) -> float:
        """Battery needed to fly from the current location to the charger (0 if the drone is already charging).

        The drone moves by `Speed` in each step and reaches the target in the step in which it is closer than `Speed`,
        so the flight takes floor(distance / Speed) + 1 steps (the drone runs out of battery if it arrives with 0).
        """
        if self.state == DroneState.CHARGING:
            return 0
        distance = self.location.distance(self.simulation.charger.location)
        return Drone.MovingEnergyConsumption * (math.floor(distance / Drone.Speed) + 1)

    @property
    def target_id(self):
        if self.target:
            return self.target.id
        return None

    @property
    def target_field(self):
        """Id of the target field (the drone is moving to the field or protecting it), None otherwise."""
        if isinstance(self.target, Field):
            return self.target.id
        return None

    @property
    def target_charger(self):
        """Id of the charger (the drone is moving to the charger or charging), None otherwise."""
        if isinstance(self.target, Charger):
            return self.target.id
        return None
