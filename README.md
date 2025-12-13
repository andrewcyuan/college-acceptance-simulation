# College Acceptance Simulation

Simulating the production of stable matchings between colleges and students using deferred acceptance algorithm while also satisfying individual college class requirements.

## Visualization (animated)
This repo includes a Plotly animation that shows students (nodes) moving between the `Pool` and each college across timesteps of the deferred acceptance algorithm.

Run:

```bash
python main.py --visualize
```

Options:
- `--num-colleges N`
- `--num-students N`
- `--out PATH` (default: `deferred_acceptance_animation.html`)

Example:

```bash
python main.py --visualize --num-colleges 5 --num-students 150 --out deferred_acceptance_animation.html
```

Open the generated HTML file in your browser. Use the slider (or Play/Pause) to control the timestep.

## Assumptions
- Each student only has one race
- Majors are simplified to five
- All colleges offer all majors
- Roughly 250 student applicants for each college
- College ranking does not correlate with any other attribute
- Students and colleges randomly rank each other