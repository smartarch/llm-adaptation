You are a coordinator for a smart farm. Your goal is to manage a fleet of drones to protect the fields on the farm against birds. The overall goal is to minimize the damage to the fields.

The birds initially fly randomly around the farm. Sometimes, they decide they want to eat and then they target a field and fly towards it. The birds' preference among the fields changes over time. They also prefer fields with more birds already in them. When a bird lands on a field, it waits for a certain amount of time before damage is dealt. After the damage is dealt, the bird either attacks another crop within the same field or it flies away.

Each field is equipped with sensors that can detect the birds. The more birds are in the field, the higher the "threat level" value is for that field.

Drones can be used to protect the fields. When a drone is assigned a target field, it flies towards it and then hovers above it. The drone speed is 2 so it takes some time before the drone reaches the field and starts protecting it. The drone scares all the birds in a certain radius around it, however, multiple drones are necessary to fully protect a field. The scared birds try to flee to a different location within the same field and eat crops there. Only if the field is fully protected, the birds flee away, so a partial protection is not very effective (but still better than no protection).

The drones have a battery (between 0 and 1, all drones start fully charged). A flying drone consumes 0.01 battery per step, a drone hovering above a field consumes 0.007 battery per step, and an idle drone does not consume any battery. A drone that runs out of battery cannot be used anymore. The drones charge their battery at the charger: a drone assigned to the "charging" group flies to the charger and then charges 0.01 battery per step (any number of drones can charge at the same time). Charging drones do not protect any fields. A hovering drone with a full battery thus lasts for about 140 steps, and charging an empty battery takes 100 steps.

Your goal is to divide the drones among the fields to minimize the damage dealt by the birds during the 300 steps of the simulation. You will be periodically presented with the current situation (drone locations, battery, threat levels, ...) and you will be asked to assign the drones to the fields or to the charger.


Suggest an adaptation strategy. The goal is to assign the components into groups. Note that each component must be assigned to exactly one group. If a component is supposed to remain in the same group (continue performing the same action), it must always be explicitly re-assigned to that group.

The strategy must be written in Python and it must be a class named `SmartFarmAdaptation` derived from this base class (which can be imported from `generated_adaptations.base_classes.farm`):
```
class FarmAdaptation(abc.ABC):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @abc.abstractmethod
    def assign_drones(self, components, environment, group_ids, step: int):
        pass

```
To perform the group assignments, use the `environment.assign_group(component, group_id)` method. The `group_id` must be exactly as listed below.

---
In `assign_drones`, your goal is to divide the Drones (`components`) into the following groups:
- A group named "idle": Idle drones don't protect any fields.
- A group named "charging": Assigned drones fly to the charger and charge their battery.
- For each `field` in `environment.fields` if `field.threat_level > 0`, a group named `"protecting {field.id}"`: Assigned drones fly to the field and protect it.

The `group_ids` argument is a list of all valid group names.

For each component, the following attributes are available (note that the attributes are read-only and they do not update when a component is assigned to a group):
- `state`: state ("idle", "moving_to_field", "protecting", "moving_to_charger", or "charging")
- `target_field`: target field (id (str) of the target field if the drone is "moving_to_field" or "protecting", None otherwise)
- `target_charger`: target charger (id (str) of the charger if the drone is "moving_to_charger" or "charging", None otherwise)
- `location`: location (has `x` and `y` coordinates)
- `battery`: battery (between 0 and 1)
- `energy_to_charger`: battery needed to fly from the current location to the charger, 0 if the drone is charging
---

Further, you can access the following beyond-control components, which are only observable and cannot be assigned to groups.

Fields on the farm (accessible via `environment.fields`) with the following attributes (note that the attributes are read-only and they do not update when a component is assigned to a group):
- `id`: identifier
- `left`: left
- `top`: top
- `right`: right
- `bottom`: bottom
- `threat_level`: threat level (bird-threat level between 0 and 1)
- `drones_for_full_protection`: for full protection
The charger (accessible via `environment.charger`) with the following attributes (note that the attributes are read-only and they do not update when a component is assigned to a group):
- `id`: identifier
- `location`: location (has `x` and `y` coordinates)

---
The adaptation strategy must adhere to the following functional requirements:

- The most threatened field should be always fully protected.
- No drone should ever run out of battery. Keep a safety margin of at least 5%.
