---
title: "Creating Forms in Scripterâ\x80\x8B"
source: https://ccmanual.issabel.com/en/previous-setup/create-scripts.html
system: issabel
component: en
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

# Creating Forms in Scripter [â](#creating-forms-in-scripter)

  

`Scripter` is a tool that allows creating interactive decision trees, surveys, dynamic forms, or web-based tutorials. The collected data can be saved in any system with a RESTFul API, and dynamic data can be retrieved from remote web tools offering web-based APIs. It can be integrated into `Issabel Contact Center` through a paid license.

## Creating a `Script` [â](#creating-a-script)

To configure `scripts`, it is necessary to access the administration interface of the `PBX` with an account that has administrative permissions and navigate to `Contact Center` â `Panel Manager`. It is also possible to access it via the URL: `https://domain_pbx/fop2/admin`. Once there, you need to access the **Scripter** section. Here, you will find a list of forms, as well as options to create or edit records. To add a new `script`, click on the **Add** button. Creating forms is simple: every time a node is created, there is a **Data Entry** tab where form fields can be added to that particular node. All **data entry** fields will be listed at the end of the node content and before the question or answers that may have been defined.

![List of created scripts](/assets/scripts_list.nF41nJDd.webp)

![Add a new script](/assets/add_script.HlGyFSwy.webp)

## Configuring Data Entry Nodes [â](#configuring-data-entry-nodes)

Once a `script` is created, it is possible to edit its nodes from the `scripts` list. Click on **Edit Nodes** in the record to be modified. For a new `script`, it is necessary to add or modify nodes as required.

![Edit nodes](/assets/edit_notes_script_in_list.Bb_7j5Nr.webp)

![Add node record](/assets/nodes_list.zB0dVkkr.webp)

To do this, click on Add, and a form will appear to register the node content. Having a question-type node allows linking it to another. To create a form for entering data, click on the **Data Entry** tab as shown below:

![Data entry tab in nodes](/assets/data_entry_field_access.AQYqt0HB.webp)

A pop-up window will appear with the configuration data for the field to be added. The following parameters are available:

- **Field Type:** Refers to the type of data to be assigned to the new field. Available options are: Single-line text, Multi-line text, Number, Date, Checkbox, Radio Buttons, List Box, Hidden, Likert Scale, Rating 0-10, Webhook Lookup.
- **Variable Name:** Refers to the name assigned to the variable corresponding to the field to be created. Variables can be passed to other systems being integrated via API or Webhook.
- **Label/Placeholder:** This labels the field for end users. Labels appear outside the edit box, and placeholders appear inside.
- It is also possible to set whether the field will require a mandatory response.

It is important to consider some points: Likert scales are widely used to measure attitudes and opinions with greater precision than a simple "yes/no" question. Their configuration is slightly more complex than single-line entries. The label will be the question the user will answer. Additionally, there are Topics and Values. These must be entered one per line (without leaving a blank line at the end, as it will appear as an empty topic or value).

![Add data entry field](/assets/field_parameters_entry_data_script.ZWD4jMi8.webp)

![Likert scale data field](/assets/add_field_liker_scale_scripts.Z0ZsAOUt.webp)

Once the node fields are configured, it is necessary to add an option to end the `script` flow. To do this, first click on the **Answers** tab, and then on the **Add Answer** button. In the answer to be configured, assign text, a follow-up link (referring to the destination of the answer, where you can choose an option for the destination to be a new node to create or select from the list of other existing nodes), and a rating.

![Add answer linking to another node](/assets/add_answer_node_script.4GxYIctq.webp)

![Add answer linking to another node](/assets/new_node_from_previous_node_script.0OTk7m1a.webp)

In the content of a node, it is possible to add variables enclosed in {}, so the variable content is rendered when the form is filled out, making it more interactive and personalized. To perform advanced actions, such as saving information, when a node is completed, the **Web Hook** tab can be configured. There, an API template must be selected. Finally, it is always important to save the node changes.

![Add advanced actions in nodes](/assets/web_hook_node_script.5XOhAwza.webp)

In the node list, a preview of the created flow can be performed to verify its functionality. Additionally, from the list of available `scripts`, it is possible to view the saved data (if applicable). The `scripts` can be assigned to campaigns within their configuration as needed.

![Access node preview](/assets/preview_nodes_script_list.wJLLTmba.webp)

![Node preview](/assets/preview_nodes_script.LOHYbVRe.webp)

![Access saved data in scripts](/assets/stored_data_access_scripts.rNuK15FN.webp)

`Scripts` are an essential tool for optimizing call center operations, adapting to the various goals and dynamics of the configured campaigns.

  

If there is any incorrect or incomplete information, or additional information needs to be generated, please write to [isscc@issabel.com](mailto:isscc@issabel.com)
