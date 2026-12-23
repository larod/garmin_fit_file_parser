# garmin_fit_file_parser
 
Turn a Garmin running `.fit` file into compact JSON that a person, script or local LLM can read. It runs on your machine and uses only the Python standard library.
 
## What you get
 
- **Totals:** distance, time, pace, heart rate, power, ascent, calories, training effect, load, RPE and estimated sweat loss
- **Segments:** pace, heart rate, power, cadence, step length, ground contact time, vertical oscillation, balance, temperature and ascent
- **Workout targets:** whether each segment with a pace target was `inside`, `faster` or `slower`
- **HR band (optional):** percentage of samples below, inside and above your range
 
Auto-laps that belong to the same workout step are merged. Values the watch did not record may be `null` or left out.
 
## Command line
 
```bash
python3 garmin_fit_file_parser.py activity.fit
python3 garmin_fit_file_parser.py activity.fit 130 150   # with an HR band (low high)
```
 
The command line takes an unzipped `.fit` file.
 
## Example output (shortened)
 
```json
{"workout":"4x5:00@SubLT2",
 "total":{"miles":5.03,"pace_per_mi":"10:00","avg_hr":135},
 "segments":[
  {"segment":"rep 1","time_s":300,"pace_per_mi":"8:50","avg_hr":140,
   "target_pace":"8:15-9:15","vs_target":"inside"}]}
```
 
## Hermes Agent plugin
 
The plugin registers a `fit_summary` tool. It needs a folder containing `plugin.yaml`, `__init__.py` and `fit_summary.py`.
 
```bash
mkdir -p ~/.hermes/plugins
cp -r fit-summary ~/.hermes/plugins/
hermes plugins enable fit-summary
```
 
Restart Hermes, then ask:
 
> Use garmin_fit_file_parser on /path/to/activity.fit and debrief my run.
 
The tool accepts `.fit` files or a `.zip` containing one (the first is read), plus optional `hr_low` and `hr_high`.
 
## Limitations
 
- Built for running, with distance and pace in miles.
- Uses a small custom parser, not Garmin's FIT SDK.
- Connect IQ developer fields are skipped.
- Tested on a single structured run. The plugin handler was tested outside Hermes.
- Check results against Garmin Connect before relying on them.
 
## Privacy
 
`.fit` files can contain GPS tracks and health data. Don't commit them. Add this to `.gitignore`:
 
```
*.fit
*.zip
__pycache__/
```
 
## Disclaimer
 
Not affiliated with or endorsed by Garmin or Nous Research. Not medical or coaching advice.
 
