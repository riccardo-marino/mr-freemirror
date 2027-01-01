<?php
defined('WP_UNINSTALL_PLUGIN') || exit;
delete_option('mrfm_selection');
foreach (['secret','plan','state','history','schema'] as $suffix) delete_option('mrfm_'.$suffix);
delete_option('mrfm_badge');
delete_option('mrfm_public_hold');delete_option('mrfm_public_report');
