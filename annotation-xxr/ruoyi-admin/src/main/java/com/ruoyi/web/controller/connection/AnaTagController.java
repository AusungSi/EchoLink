/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/11/17
 * @Time        : 18:04
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.system.domain.AnaTag;
import com.ruoyi.system.service.AnaTagService;
import io.swagger.annotations.Api;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import static com.ruoyi.common.core.domain.AjaxResult.success;

@Api
@RestController
@RequestMapping("/tags")
public class AnaTagController {
    @Autowired
    AnaTagService anaTagService;

    @PreAuthorize("@ss.hasPermi('tags')")
    @GetMapping
    public AjaxResult getInfo() {
        return success(anaTagService.getAllTags());
    }

    @PreAuthorize("@ss.hasPermi('tags')")
    @PostMapping
    public AjaxResult insertTag(@RequestBody AnaTag anaTag){
        return success(anaTagService.insertAnaTag(anaTag));
    }

    @PreAuthorize("@ss.hasPermi('tags')")
    @DeleteMapping("/{id}")
    public AjaxResult deleteTag(@PathVariable Long id){
        return success(anaTagService.deleteAnaTagById(id));
    }
}
