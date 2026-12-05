package com.ruoyi.system.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.ruoyi.system.domain.AnaImage;
import com.ruoyi.system.mapper.AnaImageMapper;
import com.ruoyi.system.service.AnaImageService;
import org.springframework.stereotype.Service;

@Service
public class AnaImageServiceImpl extends ServiceImpl<AnaImageMapper, AnaImage> implements AnaImageService {
    @Override
    public AnaImage upsertWorkflowImage(AnaImage image) {
        AnaImage existing = getOne(new LambdaQueryWrapper<AnaImage>()
                .eq(AnaImage::getDataSet, image.getDataSet())
                .eq(AnaImage::getRelativePath, image.getRelativePath()), false);
        if (existing == null) {
            if (image.getAnnotationState() == null) image.setAnnotationState("0");
            save(image);
            return image;
        }
        image.setId(existing.getId());
        if (image.getAnnotationState() == null) image.setAnnotationState(existing.getAnnotationState());
        updateById(image);
        return getById(existing.getId());
    }
}
