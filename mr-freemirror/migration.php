<?php
namespace RiccardoMarino\MRFreeMirror;
defined('ABSPATH') || exit;

// Only this adapter knows the previous WordPress identifiers.
const PREVIOUS_FILE = 'io-freemirror/io-freemirror.php';
function migrate_names(){
    if (get_option('mrfm_schema')==='1') return;
    $keys=['selection','plan','state','history','secret'];
    foreach ($keys as $suffix){
        $old=get_option('iofm_'.$suffix,null);
        if ($old===null) continue;
        $new='mrfm_'.$suffix;
        if(get_option($new,null)===null) add_option($new,$old,'',false);
        if(get_option($new,null)!==$old) {
            wp_die('MR FreeMirror: conflicting settings. Original options retained.','',['response'=>409]);
        }
    }
    add_option('mrfm_schema','1','',false);
    if(get_option('mrfm_schema')!=='1')wp_die('MR FreeMirror: migration incomplete.','',['response'=>500]);
}
register_activation_hook(__DIR__.'/mr-freemirror.php',function($network){
    if($network)wp_die('Activate MR FreeMirror on individual sites only.');
    migrate_names();
    if(is_plugin_active(PREVIOUS_FILE) && !is_plugin_active_for_network(PREVIOUS_FILE)){
        deactivate_plugins(PREVIOUS_FILE,true,false);
    }
});
// Also handle deployments that skip WordPress activation hooks.
add_action('init',__NAMESPACE__.'\\migrate_names',1);
function language_preference(){
    $uid=get_current_user_id();
    if(!$uid)return '';
    if(!metadata_exists('user',$uid,'mrfm_ui')){
        $old=get_user_meta($uid,'iofm_ui',true);
        if(in_array($old,['it','en'],true))add_user_meta($uid,'mrfm_ui',$old,true);
    }
    return get_user_meta($uid,'mrfm_ui',true);
}
add_action('admin_init',function(){
    global $pagenow;
    if($pagenow==='tools.php' && ($_GET['page']??'')==='io-freemirror' && current_user_can('manage_options')){
        wp_safe_redirect(admin_url('tools.php?page=mr-freemirror'));
        exit;
    }
},1);
// The already installed desktop agent sends the old action. Both use the same authentication.
add_action('admin_post_nopriv_iofm_sync',__NAMESPACE__.'\\sync');
add_action('admin_post_iofm_sync',__NAMESPACE__.'\\sync');
