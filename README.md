# Cerise Cookbook for Home Assistant

Your recipes, meal plan and shared family shopping list from [Cerise Cookbook](https://cerise-app--web.expo.app), in Home Assistant.

Cerise Cookbook is a free recipes and groceries app for families: save and share recipes, plan what to cook, and keep one shopping list for the whole household. Nothing to host yourself: create an account and you're ready.

🇧🇪 **In Belgium, Cerise also fills your online basket for you.** Send your shopping list or a recipe's ingredients to **Delhaize**, **Albert Heijn** or **Colruyt Collect&Go** from the Cerise app, with this week's promotions shown on your list. Plan dinner, add the ingredients by voice from Home Assistant, and order from the app.

## What you get

| Entity | What it does |
|---|---|
| 🛒 **Shopping list** (`todo`) | Your household's shopping list. Add, tick or remove items from your dashboard, or by voice with Assist: *“Add milk to the shopping list”*. Changes show up in the Cerise app for the whole family. |
| 📅 **Meals** (`calendar`) | The recipes you planned for a day, as all-day events. |
| 🍽️ **Tonight's dinner** (`sensor`) | The recipe planned for today. Attributes `tomorrow` and `options` (recipes without a day yet) make a good morning briefing or dinner reminder. |
| 👩‍🍳 **Recipes to cook** (`sensor`) | How many recipes are waiting “to cook”, with the list. |

Data refreshes every minute. Cooked recipes and ticked items disappear by themselves.

## Install

1. In HACS, search for **Cerise Cookbook** and download it. Restart Home Assistant.
   *(Not listed yet? HACS → ⋮ → Custom repositories → add `https://github.com/cerise-cookbook/home-assistant-cerise-cookbook`, type Integration.)*
2. Go to **Settings → Devices & services → Add integration → Cerise Cookbook**.
3. Home Assistant shows a code and a link. **Keep that window open**, open the link (on your phone is fine), log in (or create a free account), check the code and tap **Connect**. The Home Assistant window finishes by itself within a few seconds. The code is valid for 15 minutes.

No password goes into Home Assistant: it makes its own secret key, and you approve it in the app, like signing in on a TV.

To disconnect: in the Cerise app, **Settings → Home Assistant → Disconnect**. Home Assistant then asks to connect again.

## Examples

**Dinner reminder at 17:00**: tonight's recipe, or ideas when nothing is planned

```yaml
triggers:
  - trigger: time
    at: "17:00:00"
actions:
  - action: notify.notify
    data:
      message: >
        {% set e = 'sensor.cerise_cookbook_tonight_s_dinner' %}
        {% if states(e) not in ['unknown', 'unavailable'] %}
          Tonight: {{ states(e) }}
        {% else %}
          Nothing planned yet. Ideas: {{ state_attr(e, 'options')[:3] | join(', ') }}
        {% endif %}
```

**Add to the list by voice**: works out of the box with Assist and any voice assistant linked to Home Assistant. Say *“Add eggs to the shopping list”* (use the list's name as shown in Home Assistant).

## Privacy

The integration only reads your shopping list and the recipes “to cook”, and can add, tick and remove shopping-list items. See the [Cerise privacy policy](https://cerise-app--web.expo.app/privacy).

## Feedback

Ideas or problems: [open an issue](https://github.com/cerise-cookbook/home-assistant-cerise-cookbook/issues), or use **Settings → Ideas and feedback** in the app.
