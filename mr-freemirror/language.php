<?php
namespace RiccardoMarino\MRFreeMirror;
defined('ABSPATH') || exit;
function ui($en,$it){
    $choice=language_preference();
    return ($choice==='it'||($choice!=='en'&&substr(determine_locale(),0,2)==='it'))?$it:$en;
}
function language_picker(){
    echo '<form method="post" style="float:right;margin:10px 0" action="'.esc_url(admin_url('admin-post.php')).'">';
    wp_nonce_field('mrfm_language');
    echo '<input type="hidden" name="action" value="mrfm_language"><label>Language / Lingua <select name="lang">';
    $choice=language_preference();
    foreach([''=>'WordPress','en'=>'English','it'=>'Italiano'] as $k=>$label)
        echo '<option value="'.esc_attr($k).'" '.selected($k,$choice,false).'>'.esc_html($label).'</option>';
    echo '</select></label> <button class="button">'.esc_html(ui('Apply','Applica')).'</button></form>';
}
add_action('admin_post_mrfm_language',function(){
    if(!current_user_can('manage_options'))wp_die('Forbidden','',['response'=>403]);
    check_admin_referer('mrfm_language');
    $lang=$_POST['lang']??'';
    if(in_array($lang,['','it','en'],true))update_user_meta(get_current_user_id(),'mrfm_ui',$lang);
    go_back();
});
