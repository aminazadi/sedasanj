---
title: FreePBX Open Source - Adding fwconsole commands
source: https://sangomakb.atlassian.net/wiki/spaces/FP/pages/10650096/FreePBX+Open+Source+-+Adding+fwconsole+commands
system: freepbx
component: FreePBX Open Source - FWConsole Development
version: all
kind: reference
tags: []
last_verified: '2026-12-05'
---

**Table of Contents**

## Introduction

This page covers making command classes for fwconsole. The fwconsole is built with symfony console and their documentation can be referenced for using symfony internals.

## Skeleton File

The class should be  $WEBROOT/admin/modules/$MODULE/Console/Classname.class.php

wide1800setName('helloworld')
        ->setAliases(array('hw'))
        ->setDescription('This says hello to the world')
        ->setDefinition(array(
            new InputOption('flag', 'f', InputOption::VALUE\_NONE, 'We are setting F flag'),
            new InputOption('dlag', 'd', InputOption::VALUE\_REQUIRED | InputOption::VALUE\_IS\_ARRAY, 'We are setting D flag'),
            new InputArgument('args', InputArgument::IS\_ARRAY, 'farrrrrrgs', null),))
        ->setHelp('Long Help Message here FORMATTED STRING');
    }
    protected function execute(InputInterface $input, OutputInterface $output){
        $arg = $input->getArgument('args');
        $dlag = $input->getOption('dlag');
        if ($input->getOption('flag')) {
            $text = "Flag Set.";
        } else {
            $text = "No Flag Set";
        }
        $output->writeln($text);
        if($dlag){ print\_r($dlag);}
    }
 
}]]>

## Namespace

All Commands should be in the namespace:  FreePBX\Console\Command

wide1800

## Includes

These are the base includes. You may have others depending on the components you use.

wide1800

## Requires Methods

### configure

You **must** have at a minimum InputArgument because your command is arg 0

fwconfig mycommand bar

array:

    0 => mycommand

    1 => bar

wide1800setName('helloworld')
        ->setAliases(array('hw'))
        ->setDescription('This says hello to the world')
        ->setDefinition(array(
            new InputOption('flag', 'f', InputOption::VALUE\_NONE, 'We are setting F flag'),
            new InputOption('dlag', 'd', InputOption::VALUE\_REQUIRED | InputOption::VALUE\_IS\_ARRAY, 'We are setting D flag'),
            new InputArgument('args', InputArgument::IS\_ARRAY, 'farrrrrrgs', null),))
        ->setHelp('Long Help Message here FORMATTED STRING');
    }]]>

Flag(option) syntax:

InputOption([longname],[shortcut],[Type],[help text])

You can set 3 types of flags:

**Flag no argument**

wide1800

**Single use flag with arg**

wide1800

**Multi-use flag with argument**

wide1800

### execute

wide1800getArgument('args');
    $dlag = $input->getOption('flag');
    if ($input->getOption('flag')) {
        $text = "Flag Set.";
    } else {
        $text = "No Flag Set";
    }
    $output->writeln($text);
    if($dlag){ print\_r($dlag);}
}]]>

## Module XML Lazy Loading

Starting in Framework 14.0.8 and Framework 15.0.7 Console commands now support "Lazy Loading". The Symfony Console (which is what FreePBX uses to do console commands) suffered a shortcoming since day one: you must instantiate all commands to register them in the console application. The reason is that even the command name itself is defined inside a method called configure(), so you must instantiate the command class to configure it and get the command name.

This means that for every "command" that was directly run the system would still load every single OTHER console command. With module XML loading this is not longer the case (and don't worry the system will fall back to the older method easily!)

See more here: <https://symfony.com/blog/new-in-symfony-3-4-lazy-commands>

To get this working just add a console block to the module.xml file as follows:

wide1800
    
        endpoint
        epm
        ep
        Endpoint
    
]]>

- **name:** The name of the command, MUST be the same name you use in the method setName()
- **alias(es):** The name of the aliases for this command, MUST be the same name(s) you set in the array of setAlias()
- **class:** The name of the class file in the console/ folder to load for this. If not set then name is assumed. Resulting format would be: rawname/Console/<class>.class.php

  - EX: rawname/Console/Endpoint.class.php

## Hooks

### Hooking in to fwconfig start/stop

**module.xml**

wide1800
        
                preAsteriskHooks
                postAsteriskHooks
        
        
                preAsteriskHooks
                postAsteriskHooks
        
]]>

**Classname.class.php**

wide1800writeln("This is from Classname");
} 
public function postAsteriskHooks($output) {
  $output->writeln("This is from Classname");
}]]>
