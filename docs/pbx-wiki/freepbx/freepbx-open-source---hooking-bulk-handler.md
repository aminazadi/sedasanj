---
title: FreePBX Open Source - Hooking Bulk Handler
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10519041/FreePBX+Open+Source+-+Hooking+Bulk+Handler
system: freepbx
component: FreePBX Open Source - FreePBX 13 and Higher
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

## XML

Add the hook to the hooks section of your module's module.xml

**module.xml**

wide1800
    
        bulkhandlerGetHeaders
        bulkhandlerImport
        bulkhandlerExport
    
]]>

## Methods

### getHeaders

Expects a multidimensional array back with the key as the field name with 1 child item of description

**Yourmodule.class.php**

wide1800 array(
                    'description' => \_('Your module item 1 should be foo or bar')
                ),
                'yourmodule\_item2' => array(
                    'description' => \_('Your module item 2 should be bar or baz'),
                )
            );
            return $headers;
            break;
        }
    }]]>

### import

This function will be passed the type and a blob of data for you to handle. The data will be an array with one item for each row.

You should return array with a bool status.

**Yourmodule.class.php**

wide1800 $value) {
                            if (substr($key, 0, 9) == 'mymodule\_') {
                                $settingname = substr($key, 9);
                                    switch ($settingname) {
                                        case 'item1':
                                        case 'item2':
                                            $settings[$settingname] = explode('-', $value);
                                        break;
                                        default:
                                            $settings[$settingname] = $value;
                                        break;
                                    }
                                }
                            }
                            if (!empty($settings) && count($settings) > 0) {
                                $this->addSettingsById($extension, $settings);
                            }
                        }
                        $ret = array(
                            'status' => true,
                        );
                break;
        }
        return $ret;
    }]]>

### export

You should return back null or a multidimensional array with the key as the extension and the settings as an array

**Yourmodule.class.php**

wide1800listAll();
            foreach ($extensions as $extension) {
                $settings = $this->getSettingsById($extension, true);
                $psettings = array();
                foreach ($settings as $key => $value) {
                    switch ($key) {
                    case 'item1':
                    case 'item2':
                        $psettings['mymodule\_' . $key] = ($value) ? 'yes' : '';
                        break;
                    default:
                        $psettings['findmefollow\_' . $key] = $value;
                        break;
                    }
                }
                $data[$extension] = $psettings;
            }
            break;
        }
        return $data;
    }]]>
